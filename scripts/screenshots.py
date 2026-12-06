#!/usr/bin/env python3
"""Capturas de pantalla del sitio en tema oscuro (y claro) para revisión visual.

Uso:
    python3 scripts/screenshots.py [--url http://127.0.0.1:5150]
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import time

from playwright.sync_api import sync_playwright

BASE = pathlib.Path(__file__).resolve().parent.parent
DESTINO = BASE / ".capturas"

PANTALLAS = [
    ("home", "/"),
    ("catalogo", "/catalogo"),
    ("producto", "/catalogo/pfsense-n100"),
    ("servicios", "/servicios"),
    ("ia", "/inteligencia-artificial"),
    ("seguridad", "/seguridad"),
    ("arcade", "/arcade"),
    ("juego", "/arcade/doom"),
    ("contacto", "/contacto"),
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:5150")
    parser.add_argument("--juego", default="commander-keen-1")
    parser.add_argument("--tema", default="dark", choices=["dark", "light"])
    args = parser.parse_args()

    DESTINO.mkdir(exist_ok=True)

    with sync_playwright() as p:
        navegador = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        contexto = navegador.new_context(
            viewport={"width": 1440, "height": 950},
            color_scheme=args.tema,
            device_scale_factor=1,
        )
        pagina = contexto.new_page()

        for nombre, ruta in PANTALLAS:
            pagina.goto(args.url + ruta, wait_until="networkidle")
            pagina.wait_for_timeout(700)
            pagina.screenshot(path=str(DESTINO / f"{args.tema}-{nombre}.png"))
            print("captura:", f"{args.tema}-{nombre}.png")

        # El reproductor con el juego corriendo.
        pagina.goto(f"{args.url}/arcade/{args.juego}", wait_until="networkidle")
        pagina.wait_for_timeout(500)
        pagina.screenshot(path=str(DESTINO / f"{args.tema}-juego-portada.png"))
        boton = pagina.query_selector("[data-jugar]")
        if boton:
            boton.click()
            for _ in range(60):
                if pagina.query_selector(".consola__marco canvas"):
                    break
                pagina.wait_for_timeout(1000)
            pagina.wait_for_timeout(14000)
            pagina.screenshot(path=str(DESTINO / f"{args.tema}-juego-corriendo.png"))
            print("captura:", f"{args.tema}-juego-corriendo.png")

        navegador.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
