#!/usr/bin/env python3
"""Descarga los juegos del arcade y los empaqueta como bundles .jsdos.

Un bundle ``.jsdos`` es un ZIP que contiene:

- los archivos del juego en la raíz;
- ``.jsdos/dosbox.conf``  — configuración de DOSBox-X (la lee js-dos);
- ``.jsdos/jsdos.json``  — metadatos del bundle (versión del formato).

Los juegos son versiones *shareware* y *freeware* publicadas por sus autores
en los años noventa, obtenidas del archivo de classics de
classicdosgames.com (que ya las sirve extraídas y listas para DOSBox).

Uso:
    python3 scripts/build_games.py            # descarga lo que falte y reconstruye
    python3 scripts/build_games.py --offline  # solo reconstruye desde la caché
    python3 scripts/build_games.py --only commander-keen-1

Salida:
    static/games/<slug>.jsdos    (bundles servidos por la web)
    static/img/juegos/<slug>.svg  (carátulas generadas)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import sys
import urllib.error
import urllib.request
import zipfile

BASE = pathlib.Path(__file__).resolve().parent.parent
DATOS = BASE / "data" / "juegos.json"
CACHE = BASE / "data" / ".cache" / "games"
DESTINO = BASE / "static" / "games"
CARATULAS = BASE / "static" / "img" / "juegos"

ORIGEN = "https://www.classicdosgames.com/online/zip/{nombre}.zip"
USER_AGENT = "ARMTech-Arcade/1.0 (+sitio corporativo)"

# Paleta por género: define el fondo de la carátula.
PALETAS = {
    "Plataformas": ("#1b3fa0", "#37c7d4"),
    "Disparadores": ("#7a1f3d", "#ff8a4c"),
    "Aventura": ("#2a1a5e", "#8f6cff"),
    "Arcade": ("#0f4a3c", "#2fe0cf"),
}

ICONOS = {
    "Plataformas": """
      <g fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round">
        <path d="M40 120 h40 l10 -26 h40"/>
        <path d="M130 94 h40 l12 26 h38"/>
        <path d="M78 96 v-16 h24"/>
      </g>""",
    "Disparadores": """
      <g fill="none" stroke="{c}" stroke-width="4" stroke-linejoin="round">
        <path d="M96 74 h60 l14 14 v42 h-74 z"/>
        <path d="M156 88 h22 v28 h-22"/>
        <path d="M112 74 v-12 h28 v12"/>
      </g>
      <circle cx="122" cy="102" r="9" fill="{c}" opacity=".8"/>""",
    "Aventura": """
      <g fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round">
        <path d="M112 60 l40 26 v44 l-40 26 -40 -26 v-44 z"/>
        <path d="M72 86 l40 26 40 -26"/>
        <path d="M152 130 v34"/>
      </g>""",
    "Arcade": """
      <g fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round">
        <rect x="76" y="80" width="88" height="56" rx="10"/>
        <path d="M100 96 v24 M88 108 h24"/>
        <circle cx="140" cy="104" r="6" fill="{c}"/>
        <circle cx="140" cy="120" r="6" fill="{c}" opacity=".6"/>
      </g>""",
}


def log(mensaje: str) -> None:
    print(f"[arcade] {mensaje}", flush=True)


def cargar_juegos() -> list[dict]:
    datos = json.loads(DATOS.read_text(encoding="utf-8"))
    return [j for j in datos if isinstance(j, dict)]


def dosbox_conf(ejecutable: str, titulo: str, argumentos: str = "") -> str:
    """Configuración de DOSBox-X que usa js-dos v8 dentro del bundle."""
    comando = f"{ejecutable} {argumentos}".strip()
    return f"""[dosbox]
memsize=16
title={titulo}

[cpu]
core=simple
cputype=pentium_slow
cycles=auto

[gus]
gus=true

[sblaster]
sbtype=auto
speaker=auto

[mixer]
nosound=false

[autoexec]
@ECHO OFF
mount c .
c:
{comando}
"""


def descargar(nombre: str, destino: pathlib.Path, offline: bool) -> bool:
    """Descarga el ZIP del juego a la caché. Devuelve True si está disponible."""
    if destino.exists() and destino.stat().st_size > 0:
        return True
    if offline:
        log(f"  ! sin caché y modo offline: {nombre}")
        return False

    url = ORIGEN.format(nombre=nombre)
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_suffix(".part")
    try:
        peticion = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(peticion, timeout=60) as respuesta:
            with open(temporal, "wb") as archivo:
                shutil.copyfileobj(respuesta, archivo)
        temporal.replace(destino)
        log(f"  ↓ {nombre}.zip ({destino.stat().st_size // 1024} KB)")
        return True
    except (urllib.error.URLError, OSError, TimeoutError) as error:
        temporal.unlink(missing_ok=True)
        log(f"  ! fallo al descargar {nombre}: {error}")
        return False


def construir_bundle(
    zip_juego: pathlib.Path,
    destino: pathlib.Path,
    ejecutable: str,
    titulo: str,
    argumentos: str = "",
) -> None:
    """Empaqueta el ZIP del juego como bundle .jsdos."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_suffix(".tmp")

    with zipfile.ZipFile(zip_juego) as origen:
        nombres = [n for n in origen.namelist() if not n.startswith("__MACOSX")]
        with zipfile.ZipFile(temporal, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as salida:
            for nombre in nombres:
                if nombre.endswith("/"):
                    continue
                destino_interno = nombre
                if not destino_interno.startswith(".jsdos/"):
                    destino_interno = nombre.lstrip("/")
                salida.writestr(destino_interno, origen.read(nombre))

            salida.writestr(
                ".jsdos/dosbox.conf",
                dosbox_conf(ejecutable, titulo, argumentos),
            )
            salida.writestr(
                ".jsdos/jsdos.json",
                json.dumps({"version": "8"}, indent=2),
            )

    temporal.replace(destino)


def caratula(juego: dict) -> str:
    """Genera la carátula SVG del juego."""
    slug = juego["slug"]
    titulo = str(juego.get("titulo", "Juego"))
    anio = str(juego.get("anio", ""))
    genero = str(juego.get("genero", "Arcade"))
    estudio = str(juego.get("estudio", ""))

    # Semilla determinista a partir del slug: cada juego tiene su propio tono.
    semilla = int(hashlib.sha256(slug.encode()).hexdigest()[:8], 16)
    oscuro, claro = PALETAS.get(genero, PALETAS["Arcade"])
    matiz = (semilla % 40) - 20

    titulo_limpio = (
        titulo.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    )
    estudio_limpio = (
        estudio.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    )
    icono = ICONOS.get(genero, ICONOS["Arcade"]).format(c=claro)

    # El título se parte en dos líneas como máximo.
    palabras = titulo_limpio.split()
    if len(palabras) > 2:
        corte = len(palabras) // 2
        linea1 = " ".join(palabras[:corte])
        linea2 = " ".join(palabras[corte:])
    else:
        linea1 = titulo_limpio
        linea2 = ""

    pixeles = []
    for fila in range(6):
        for columna in range(18):
            if (semilla >> ((fila * 18 + columna) % 40)) & 1:
                x = 24 + columna * 24
                y = 300 + fila * 9
                pixeles.append(
                    f'<rect x="{x}" y="{y}" width="16" height="5" rx="1.5" '
                    f'fill="{claro}" opacity="{0.06 + ((fila + columna) % 4) * 0.05:.2f}"/>'
                )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 360" role="img" fill="none">
  <defs>
    <linearGradient id="fondo" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{oscuro}"/>
      <stop offset="100%" stop-color="#070b16"/>
    </linearGradient>
    <linearGradient id="vineta" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#000" stop-opacity="0"/>
      <stop offset="100%" stop-color="#000" stop-opacity=".65"/>
    </linearGradient>
    <linearGradient id="banda" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{oscuro}"/>
      <stop offset="100%" stop-color="{claro}"/>
    </linearGradient>
  </defs>

  <rect width="480" height="360" fill="url(#fondo)"/>
  <g opacity=".16">
    <path d="M0 288 L480 176" stroke="{claro}" stroke-width="70" stroke-linecap="round"/>
    <path d="M0 330 L480 218" stroke="{claro}" stroke-width="24" stroke-linecap="round" opacity=".6"/>
  </g>
  <g transform="translate(288,62)">{icono}</g>

  <rect width="480" height="360" fill="url(#vineta)"/>

  <g>
    {''.join(pixeles)}
  </g>

  <rect x="0" y="0" width="480" height="4" fill="url(#banda)"/>

  <g font-family="'JetBrains Mono','SF Mono',ui-monospace,monospace">
    <text x="24" y="44" font-size="12" fill="{claro}" letter-spacing="3">{genero.upper()}</text>
    <text x="24" y="222" font-size="30" font-weight="700" fill="#f2f6ff"
          font-family="'Inter','Segoe UI',system-ui,sans-serif">{linea1}</text>
    {f'<text x="24" y="256" font-size="30" font-weight="700" fill="#f2f6ff" font-family="\'Inter\',\'Segoe UI\',system-ui,sans-serif">{linea2}</text>' if linea2 else ''}
    <text x="24" y="286" font-size="13" fill="#aab7d4">{estudio_limpio}</text>
    <text x="456" y="286" font-size="13" fill="{claro}" text-anchor="end">{anio}</text>
  </g>

  <g opacity=".5">
    <rect x="24" y="326" width="120" height="2" fill="{claro}"/>
  </g>
</svg>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Construye los bundles del arcade")
    parser.add_argument("--offline", action="store_true", help="no descargar, solo usar la caché")
    parser.add_argument("--only", help="construir únicamente un juego (por slug)")
    parser.add_argument("--sin-caratulas", action="store_true", help="no regenerar las carátulas")
    args = parser.parse_args()

    juegos = cargar_juegos()
    if args.only:
        juegos = [j for j in juegos if j.get("slug") == args.only]
        if not juegos:
            log(f"no se encontró el juego '{args.only}'")
            return 1

    DESTINO.mkdir(parents=True, exist_ok=True)
    CARATULAS.mkdir(parents=True, exist_ok=True)

    ok = 0
    fallos = []
    for juego in juegos:
        slug = juego["slug"]
        nombre = juego.get("zip_origen") or slug
        ejecutable = juego.get("ejecutable") or ""
        argumentos = juego.get("argumentos") or ""
        titulo = juego.get("titulo", slug)

        log(f"· {titulo} ({nombre})")
        zip_cache = CACHE / f"{nombre}.zip"
        if not descargar(nombre, zip_cache, args.offline):
            fallos.append(slug)
            continue

        try:
            with zipfile.ZipFile(zip_cache) as prueba:
                nombres = {n.lower() for n in prueba.namelist()}
        except zipfile.BadZipFile as error:
            log(f"  ! ZIP inválido: {error}")
            fallos.append(slug)
            continue

        # Verifica que el ejecutable exista dentro del paquete (tolera subcarpetas).
        objetivo = ejecutable.lower()
        if objetivo and not any(
            nombre.endswith(objetivo) or f"/{objetivo}" in nombre for nombre in nombres
        ):
            log(f"  ! no se encontró '{ejecutable}' dentro del ZIP")
            fallos.append(slug)
            continue

        construir_bundle(
            zip_cache,
            DESTINO / f"{slug}.jsdos",
            ejecutable,
            titulo,
            argumentos,
        )
        destino = DESTINO / f"{slug}.jsdos"
        log(f"  ✓ {destino.name} ({destino.stat().st_size // 1024} KB)")

        if not args.sin_caratulas:
            (CARATULAS / f"{slug}.svg").write_text(caratula(juego), encoding="utf-8")

        ok += 1

    log(f"listos: {ok}/{len(juegos)}")
    if fallos:
        log("fallaron: " + ", ".join(fallos))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
