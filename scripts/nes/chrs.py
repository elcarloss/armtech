"""Generador del CHR (8 KB) para el homebrew de NES de ARMTech.

El CHR contiene 256 tiles de 8x8 píxeles en escala de grises (1 bit por
píxel). Los sprites se dibujan a mano y los textos se rasterizan desde una
fuente monoespaciada del sistema con Pillow.

Salida: ``static/roms/nes/atrapa.nes`` (construido por
``scripts/build_nes_roms.py``).
"""

from __future__ import annotations

from pathlib import Path

try:  # pragma: no cover - importa como paquete o como script suelto
    from .tiles import (
        BASE_DIGITOS,
        BASE_LETRAS,
        BASE_SIMBOLOS,
        TILE_BLANCO,
        TILE_CORAZON,
        TILE_ESTRELLA,
        TILE_FONDO,
        TILE_MANZANA,
        TILE_PALA,
        TILE_PALA_DER,
        indice_de,
    )
except ImportError:  # pragma: no cover
    from tiles import (
        BASE_DIGITOS,
        BASE_LETRAS,
        BASE_SIMBOLOS,
        TILE_BLANCO,
        TILE_CORAZON,
        TILE_ESTRELLA,
        TILE_FONDO,
        TILE_MANZANA,
        TILE_PALA,
        TILE_PALA_DER,
        indice_de,
    )

CANDIDATOS_FUENTE = [
    "/usr/share/fonts/Adwaita/AdwaitaMono-Regular.ttf",
    "/usr/share/fonts/Adwaita/AdwaitaMono-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
    "/System/Library/Fonts/Menlo.ttc",
]

# Sprites dibujados a mano ("#" = píxel encendido).
ARTE = {
    TILE_PALA: (
        "........",
        "..#####.",
        ".#######",
        "########",
        "########",
        "########",
        ".#######",
        "..#####.",
    ),
    TILE_PALA_DER: (
        "........",
        ".#####..",
        "#######.",
        "########",
        "########",
        "########",
        "#######.",
        ".#####..",
    ),
    TILE_MANZANA: (
        "........",
        "...##...",
        "..####..",
        ".######.",
        ".######.",
        "########",
        ".######.",
        "..####..",
    ),
    TILE_ESTRELLA: (
        "...#....",
        "...#....",
        "..###...",
        "..###...",
        "########",
        ".######.",
        "..####..",
        ".##..##.",
    ),
    TILE_CORAZON: (
        ".#..#.#.",
        "########",
        "########",
        ".######.",
        "..####..",
        "...##...",
        "........",
        "........",
    ),
    TILE_FONDO: (
        "........",
        "........",
        "..#..#..",
        "........",
        "........",
        "..#..#..",
        "........",
        "........",
    ),
}


def _bits_a_bytes(lineas: tuple[str, ...]) -> bytes:
    """Tile de 8x8 en un plano (8 bytes, un bit por píxel)."""
    datos = bytearray()
    for linea in lineas:
        fila = 0
        for caracter in linea:
            fila = (fila << 1) | (1 if caracter == "#" else 0)
        datos.append(fila)
    return bytes(datos)


def _fuente():
    from PIL import ImageFont

    for ruta in CANDIDATOS_FUENTE:
        if Path(ruta).exists():
            return ImageFont.truetype(ruta, 10)
    return ImageFont.load_default()


def _glifo(caracter: str, fuente) -> bytes:
    """Rasteriza un carácter a un tile de 8x8 en escala de grises."""
    from PIL import Image, ImageDraw

    lienzo = Image.new("L", (8, 8), 0)
    dibujo = ImageDraw.Draw(lienzo)
    dibujo.text((1, -1), caracter, font=fuente, fill=255)
    pixeles = lienzo.load()
    datos = bytearray()
    for y in range(8):
        fila = 0
        for x in range(8):
            fila = (fila << 1) | (1 if pixeles[x, y] > 110 else 0)
        datos.append(fila)
    return bytes(datos)


def _expandir(chr_: bytearray, indice: int, plano: bytes) -> None:
    """Coloca un tile de 1 bit dentro del CHR de 2 bits por píxel.

    En el formato del CHR cada tile ocupa 16 bytes: los 8 del plano bajo y
    los 8 del plano alto. Nosotros dibujamos con un solo color, así que el
    plano alto va a cero.
    """
    offset = indice * 16
    chr_[offset : offset + 8] = plano
    chr_[offset + 8 : offset + 16] = bytes(8)


def construir_chr() -> bytes:
    """Devuelve el CHR completo (8192 bytes = 512 tiles de 16 bytes)."""
    fuente = _fuente()
    chr_ = bytearray(8192)

    for indice, arte in ARTE.items():
        _expandir(chr_, indice, _bits_a_bytes(arte))

    # Fuente: dígitos, mayúsculas, minúsculas y símbolos.
    for codigo in range(32, 127):
        caracter = chr(codigo)
        indice = indice_de(caracter)
        if indice == TILE_BLANCO and caracter != " ":
            continue
        if indice * 16 + 16 > len(chr_):
            continue
        _expandir(chr_, indice, _glifo(caracter, fuente))

    return bytes(chr_)


def vista_previa(ruta: str | Path) -> None:
    """Guarda un PNG con los tiles usados (sólo para depurar)."""
    from PIL import Image

    datos = construir_chr()
    usados = sorted(set(ARTE) | set(range(BASE_DIGITOS, BASE_DIGITOS + 10))
                    | set(range(BASE_LETRAS, BASE_LETRAS + 26))
                    | set(range(BASE_SIMBOLOS, BASE_SIMBOLOS + 8)))
    columnas = 16
    filas = (len(usados) + columnas - 1) // columnas
    imagen = Image.new("L", (columnas * 8, filas * 8), 0)
    for posicion, indice in enumerate(usados):
        origen = indice * 16
        expandido = bytearray()
        for fila in datos[origen : origen + 8]:
            for bit in range(7, -1, -1):
                expandido.append(255 if fila & (1 << bit) else 0)
        tile = Image.frombytes("L", (8, 8), bytes(expandido))
        imagen.paste(tile, ((posicion % columnas) * 8, (posicion // columnas) * 8))
    imagen.resize((columnas * 8 * 4, filas * 8 * 4), Image.NEAREST).save(ruta)
