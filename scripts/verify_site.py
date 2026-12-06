#!/usr/bin/env python3
"""Verificación end-to-end del sitio con un navegador real (Chromium).

Recorre las páginas principales, comprueba que el CSS/JS cargan sin errores y
arranca el emulador del arcade para confirmar que el juego realmente bootea.

Uso:
    python3 scripts/verify_site.py [--url http://127.0.0.1:5150] [--juego doom]
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import time

from playwright.sync_api import sync_playwright

BASE = pathlib.Path(__file__).resolve().parent.parent
CAPTURAS = BASE / ".capturas"

RUTAS = [
    "/",
    "/catalogo",
    "/catalogo?categoria=router",
    "/catalogo?q=pfSense",
    "/catalogo/rpi5-8gb",
    "/servicios",
    "/inteligencia-artificial",
    "/seguridad",
    "/arcade",
    "/arcade/doom",
    "/contacto",
    "/aviso-legal",
    "/privacidad",
    "/no-existe",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:5150")
    parser.add_argument("--juego", default="doom", help="slug del juego a arrancar")
    parser.add_argument("--espera", type=int, default=45, help="segundos de espera del emulador")
    args = parser.parse_args()

    CAPTURAS.mkdir(exist_ok=True)
    fallos: list[str] = []

    with sync_playwright() as p:
        navegador = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        pagina = navegador.new_page(viewport={"width": 1440, "height": 950})

        errores: list[str] = []
        # js-dos llama a document.exitFullscreen() al arrancar. En Chromium
        # headless el documento no está "activo" y la llamada lanza una
        # excepción inocua que no ocurre en un navegador real.
        benignos = ("exitfullscreen", "document not active")
        # Marca activa mientras recorremos la ruta que debe devolver 404:
        # su error de red es intencional y no debe contar como fallo.
        esperando_404 = {"activo": False}

        def registrar(mensaje: str) -> None:
            if esperando_404["activo"]:
                return
            errores.append(mensaje)

        pagina.on("pageerror", lambda e: registrar(f"pageerror: {e}"))
        pagina.on(
            "console",
            lambda m: registrar(f"console.{m.type}: {m.text}")
            if m.type == "error"
            else None,
        )
        pagina.on(
            "response",
            lambda r: registrar(f"http {r.status}: {r.url}")
            if r.status >= 400 and "no-existe" not in r.url
            else None,
        )

        print("== páginas ==")
        for ruta in RUTAS:
            if ruta == "/no-existe":
                esperando_404["activo"] = True
            respuesta = pagina.goto(args.url + ruta, wait_until="networkidle")
            codigo = respuesta.status if respuesta else 0
            esperado = 404 if ruta == "/no-existe" else 200
            marca = "OK " if codigo == esperado else "FALLA"
            if codigo != esperado:
                fallos.append(f"{ruta} devolvió {codigo}")
            print(f"  {marca} {codigo} {ruta}")
            if ruta == "/":
                pagina.screenshot(path=str(CAPTURAS / "home.png"), full_page=False)
            if ruta == "/catalogo":
                pagina.screenshot(path=str(CAPTURAS / "catalogo.png"), full_page=False)
            if ruta == "/arcade":
                pagina.screenshot(path=str(CAPTURAS / "arcade.png"), full_page=False)
            if ruta == "/no-existe":
                esperando_404["activo"] = False

        print("== emulador ==")
        pagina.goto(f"{args.url}/arcade/{args.juego}", wait_until="networkidle")
        pagina.screenshot(path=str(CAPTURAS / f"juego-portada-{args.juego}.png"))

        boton = pagina.query_selector("[data-jugar]")
        if boton is None:
            fallos.append("no se encontró el botón de juego")
        else:
            boton.click()
            inicio = time.time()
            lienzo = False
            while time.time() - inicio < args.espera:
                if pagina.query_selector(".consola__marco canvas"):
                    lienzo = True
                    break
                pagina.wait_for_timeout(1000)

            if not lienzo:
                fallos.append("el emulador no pintó el lienzo del DOS")
                print("  FALLA no apareció el lienzo del DOS")
                pagina.screenshot(path=str(CAPTURAS / f"juego-error-{args.juego}.png"))
            else:
                # Deja que DOSBox arranque el juego y capture un fotograma real.
                pagina.wait_for_timeout(12000)
                pagina.screenshot(path=str(CAPTURAS / f"juego-{args.juego}.png"))
                estado = pagina.eval_on_selector(
                    "[data-estado]", "el => el ? el.textContent : ''"
                )
                print(f"  OK lienzo del DOS activo · estado: {estado.strip()!r}")

                # Comprobación de contenido: el lienzo no debe quedar en negro.
                pixeles = pagina.evaluate(
                    """() => {
                        const c = document.querySelector('.consola__marco canvas');
                        if (!c) return null;
                        const ctx = c.getContext('2d');
                        if (!ctx) return null;
                        const d = ctx.getImageData(0, 0, c.width, c.height).data;
                        let suma = 0, n = 0;
                        for (let i = 0; i < d.length; i += 4 * 97) {
                            suma += d[i] + d[i + 1] + d[i + 2];
                            n += 3;
                        }
                        return n ? suma / n : 0;
                    }"""
                )
                if pixeles is None:
                    print("  AVISO no se pudo leer el lienzo (posible contexto protegido)")
                else:
                    print(f"  brillo medio del lienzo: {pixeles:.2f}")
                    if pixeles < 1.0:
                        fallos.append("el lienzo del DOS se ve completamente negro")

        relevantes = [
            e
            for e in errores
            if "favicon" not in e.lower()
            and not any(marca in e.lower() for marca in benignos)
        ]
        if relevantes:
            print("== errores de consola ==")
            for error in relevantes[:15]:
                print("  ", error)
            fallos.append(f"{len(relevantes)} errores de consola")
        elif errores:
            print("== avisos conocidos (no bloqueantes) ==")
            for error in errores[:5]:
                print("  ", error)

        navegador.close()

    print()
    if fallos:
        print("FALLOS:")
        for fallo in fallos:
            print("  -", fallo)
        return 1
    print("Todo correcto. Capturas en", CAPTURAS)
    return 0


if __name__ == "__main__":
    sys.exit(main())
