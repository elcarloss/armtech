#!/usr/bin/env python3
"""Verifica que cada juego del arcade arranque de verdad en el emulador.

Para cada juego: abre la página, pulsa "Jugar", espera a que DOSBox-X arranque
y analiza el lienzo del DOS. Se mide:

- si aparece el lienzo;
- el porcentaje de píxeles iluminados (un prompt del DOS solo tiene el cursor
  y algún comando, un juego dibuja la pantalla);
- la variedad de color, para distinguir un juego de una pantalla de texto.

Al final arma una hoja de contactos con una captura de cada juego para
revisarla a simple vista.

Uso:
    python3 scripts/verify_games.py                       # todos
    python3 scripts/verify_games.py --solo tetris-3d      # uno
    python3 scripts/verify_games.py --espera 15
"""

from __future__ import annotations

import argparse
import base64
import json
import pathlib
import sys
import time

from playwright.sync_api import sync_playwright

BASE = pathlib.Path(__file__).resolve().parent.parent
CAPTURAS = BASE / ".capturas" / "juegos"

# Mide una imagen (data URL PNG) dentro del navegador. El lienzo del DOS lo
# pinta un worker con OffscreenCanvas y su toDataURL() devuelve negro, así que
# se mide la captura real del elemento.
MEDIR = """
(datos) => {
    return new Promise((resolver) => {
        const img = new Image();
        img.onload = () => {
            const tmp = document.createElement('canvas');
            tmp.width = img.naturalWidth; tmp.height = img.naturalHeight;
            const ctx = tmp.getContext('2d');
            ctx.drawImage(img, 0, 0);
            const d = ctx.getImageData(0, 0, tmp.width, tmp.height).data;
            let iluminados = 0, total = 0, suma = 0;
            const tonos = new Set();
            for (let i = 0; i < d.length; i += 4) {
                const r = d[i], g = d[i + 1], b = d[i + 2];
                const brillo = (r * 299 + g * 587 + b * 114) / 1000;
                total++; suma += brillo;
                if (brillo > 40) { iluminados++; }
                tonos.add((r >> 4) * 256 + (g >> 4) * 16 + (b >> 4));
            }
            resolver({
                ancho: tmp.width,
                alto: tmp.height,
                iluminados: +(100 * iluminados / total).toFixed(2),
                brillo: +(suma / total).toFixed(2),
                tonos: tonos.size,
            });
        };
        img.onerror = () => resolver({ error: 'no se pudo decodificar la imagen' });
        img.src = datos;
    });
}
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:5150")
    parser.add_argument("--solo", help="verificar solo un juego (slug)")
    parser.add_argument("--espera", type=int, default=14, help="segundos de juego")
    parser.add_argument("--timeout", type=int, default=70, help="segundos máximo de arranque")
    args = parser.parse_args()

    juegos = json.loads(
        (BASE / "data" / "juegos.json").read_text(encoding="utf-8")
    )
    if args.solo:
        juegos = [j for j in juegos if j["slug"] == args.solo]
        if not juegos:
            print(f"No se encontró el juego '{args.solo}'")
            return 1
    # El homebrew de NES se comprueba con scripts/verify_nes.py.
    juegos = [j for j in juegos if j.get("motor", "dos") == "dos"]

    CAPTURAS.mkdir(parents=True, exist_ok=True)
    resultados = []

    with sync_playwright() as p:
        navegador = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        pagina = navegador.new_page(viewport={"width": 1280, "height": 900})

        for juego in juegos:
            slug = juego["slug"]
            pagina.goto(f"{args.url}/arcade/{slug}", wait_until="networkidle")
            boton = pagina.query_selector("[data-jugar]")
            if boton is None:
                resultados.append({"slug": slug, "ok": False, "motivo": "sin botón"})
                print(f"  FALLA {slug}: sin botón de juego")
                continue

            boton.click()
            inicio = time.time()
            hay_lienzo = False
            while time.time() - inicio < args.timeout:
                if pagina.query_selector(".consola__marco canvas"):
                    hay_lienzo = True
                    break
                pagina.wait_for_timeout(1000)

            if not hay_lienzo:
                resultados.append({"slug": slug, "ok": False, "motivo": "no arrancó"})
                print(f"  FALLA {slug}: el emulador no pintó el lienzo")
                pagina.screenshot(path=str(CAPTURAS / f"{slug}-fallo.png"))
                continue

            pagina.wait_for_timeout(args.espera * 1000)
            captura = pagina.locator(".consola__pantalla").screenshot(
                path=str(CAPTURAS / f"{slug}.png")
            )
            datos_url = "data:image/png;base64," + base64.b64encode(captura).decode()
            try:
                medida = pagina.evaluate(MEDIR, datos_url)
            except Exception as error:  # noqa: BLE001
                medida = {"error": str(error)}

            if "error" in medida:
                resultados.append({"slug": slug, "ok": False, "motivo": medida["error"]})
                print(f"  FALLA {slug}: {medida['error']}")
                continue

            # Un prompt del DOS deja casi todo negro; un juego dibuja pantalla.
            dibuja = medida["iluminados"] >= 3.0 and medida["tonos"] >= 2
            resultados.append({"slug": slug, "ok": True, **medida})
            marca = "OK  " if dibuja else "AVISO"
            print(
                f"  {marca} {slug:22} iluminados {medida['iluminados']:6}% "
                f"brillo {medida['brillo']:6} tonos {medida['tonos']:4}"
            )

        navegador.close()

    # Hoja de contactos para revisión visual.
    if not args.solo:
        html = ["<html><head><meta charset='utf-8'><style>",
                "body{background:#0b1020;color:#e8eefc;font-family:system-ui;margin:0;padding:16px}",
                ".g{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}",
                "figure{margin:0;background:#131c30;border:1px solid #25324a;border-radius:8px;overflow:hidden}",
                "img{width:100%;display:block;image-rendering:pixelated}",
                "figcaption{padding:6px 9px;font-size:12px;color:#9fb0cd}",
                "</style></head><body><div class='g'>"]
        for juego in juegos:
            slug = juego["slug"]
            captura = CAPTURAS / f"{slug}.png"
            if captura.exists():
                datos = base64.b64encode(captura.read_bytes()).decode()
                html.append(
                    f"<figure><img src='data:image/png;base64,{datos}'>"
                    f"<figcaption>{juego['titulo']} ({juego.get('anio','')})</figcaption></figure>"
                )
        html.append("</div></body></html>")
        hoja = BASE / ".capturas" / "contacto-juegos.html"
        hoja.write_text("\n".join(html), encoding="utf-8")
        print(f"\nHoja de contactos: {hoja}")

    fallos = [r for r in resultados if not r["ok"]]
    print(f"\narrancaron: {len(resultados) - len(fallos)}/{len(resultados)}")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
