#!/usr/bin/env python3
"""Prueba del juego de NES en el navegador.

    python3 scripts/verify_nes.py [--url http://127.0.0.1:5150/arcade/atrapa]

Comprueba que el emulador arranca, que se pinta el fotograma y que el
teclado mueve la cesta.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import time

BASE = pathlib.Path(__file__).resolve().parent.parent
CAPTURAS = BASE / ".capturas"


def main() -> None:
    parser = argparse.ArgumentParser(description="Verifica el juego de NES en el navegador")
    parser.add_argument("--url", default="http://127.0.0.1:5150/arcade/atrapa")
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument(
        "--rom",
        default=str(BASE / "static" / "roms" / "nes" / "atrapa.nes"),
        help="ROM local para probar la consola",
    )
    args = parser.parse_args()

    from playwright.sync_api import sync_playwright

    CAPTURAS.mkdir(exist_ok=True)
    rom = pathlib.Path(args.rom)
    if not rom.exists():
        print(f"[nes] no existe la ROM {rom}")
        sys.exit(1)

    with sync_playwright() as p:
        navegador = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        pagina = navegador.new_page(viewport={"width": 1280, "height": 900})
        errores = []
        pagina.on("pageerror", lambda e: errores.append(str(e)))
        pagina.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)

        pagina.goto(args.url, wait_until="networkidle")
        pagina.click("[data-jugar]")
        pagina.wait_for_selector(".consola__lienzo", timeout=args.timeout * 1000)
        time.sleep(3)

        pixeles = pagina.evaluate(
            """() => {
                const c = document.querySelector('.consola__lienzo');
                if (!c) { return -1; }
                const ctx = c.getContext('2d');
                const d = ctx.getImageData(0, 0, c.width, c.height).data;
                let n = 0;
                for (let i = 0; i < d.length; i += 4) { if (d[i] > 40 || d[i + 1] > 40) { n++; } }
                return n;
            }"""
        )
        print(f"[nes] píxeles dibujados: {pixeles}")

        # La cesta se mueve con las flechas: medimos su posición horizontal.
        def posicion_cesta() -> float:
            return pagina.evaluate(
                """() => {
                    const c = document.querySelector('.consola__lienzo');
                    const ctx = c.getContext('2d');
                    const d = ctx.getImageData(0, 220, c.width, 20).data;
                    let primero = -1;
                    for (let x = 0; x < c.width; x++) {
                        let hay = false;
                        for (let y = 0; y < 20; y++) {
                            const i = (y * c.width + x) * 4;
                            // la cesta se dibuja con el color de la paleta de
                            // sprites (no es ni negro ni blanco como el fondo)
                            const blanco = d[i] === 255 && d[i + 1] === 255 && d[i + 2] === 255;
                            const negro = d[i] === 0 && d[i + 1] === 0 && d[i + 2] === 0;
                            if (!blanco && !negro) { hay = true; break; }
                        }
                        if (hay) { primero = x; break; }
                    }
                    return primero;
                }"""
            )

        inicio = posicion_cesta()
        pagina.keyboard.down("ArrowRight")
        time.sleep(1.5)
        pagina.keyboard.up("ArrowRight")
        fin = posicion_cesta()
        print(f"[nes] cesta en x={inicio} -> x={fin}")

        pagina.screenshot(path=str(CAPTURAS / "nes-juego.png"))

        if pixeles < 100:
            print("[nes] FALLO: el emulador no pinta nada")
            sys.exit(1)
        if fin <= inicio:
            print("[nes] FALLO: la cesta no se mueve con el teclado")
            sys.exit(1)
        if errores:
            print("[nes] errores en la página:")
            for e in errores[:10]:
                print("   ", e)
        print("[nes] OK")

        # --- Consola NES: carga de una ROM local ---
        pagina.goto(f"{args.url.rsplit('/arcade', 1)[0]}/arcade/nes", wait_until="networkidle")
        with pagina.expect_file_chooser() as eleccion:
            pagina.click("[data-jugar]")
        eleccion.value.set_files(str(rom))
        pagina.wait_for_selector(".consola__lienzo", timeout=args.timeout * 1000)
        time.sleep(3)
        pintados = pagina.evaluate(
            """() => {
                const c = document.querySelector('.consola__lienzo');
                const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
                let n = 0;
                for (let i = 0; i < d.length; i += 4) { if (d[i] > 40 || d[i + 1] > 40) { n++; } }
                return n;
            }"""
        )
        print(f"[nes] consola local: píxeles dibujados: {pintados}")
        pagina.screenshot(path=str(CAPTURAS / "nes-consola.png"))
        if pintados < 100:
            print("[nes] FALLO: la ROM local no se está emulando")
            navegador.close()
            sys.exit(1)
        print("[nes] consola local OK")
        navegador.close()


if __name__ == "__main__":
    main()
