"""Mapa de tiles del homebrew de NES de ARMTech.

Define la correspondencia entre caracteres ASCII y los índices de tile del
CHR de 8 KB (256 tiles de 8x8). El mismo mapa lo usan el ensamblador (para
la directiva ``.text``) y el generador de CHR (para dibujar los glifos), de
modo que ambos nunca se desincronizan.
"""

from __future__ import annotations

# Índices base dentro del CHR.
TILE_BLANCO = 0
TILE_PALA = 1
TILE_MANZANA = 2
TILE_ESTRELLA = 3
TILE_FONDO = 4
TILE_PALA_DER = 5
TILE_CORAZON = 66

BASE_DIGITOS = 16
BASE_LETRAS = 32
BASE_SIMBOLOS = 58

# Caracteres adicionales (por encima de A-Z).
SIMBOLOS = {
    " ": TILE_BLANCO,
    "!": BASE_SIMBOLOS + 0,
    "-": BASE_SIMBOLOS + 1,
    ".": BASE_SIMBOLOS + 2,
    "?": BASE_SIMBOLOS + 3,
    ":": BASE_SIMBOLOS + 4,
    "/": BASE_SIMBOLOS + 5,
    ",": BASE_SIMBOLOS + 6,
    "+": BASE_SIMBOLOS + 7,
}

# Caracteres whose tiles are drawn by hand (sprites), not by la fuente.
GLIFOS_ESPECIALES = set(SIMBOLOS)


def indice_de(caracter: str) -> int:
    """Índice de tile de un carácter ASCII."""
    if caracter in SIMBOLOS:
        return SIMBOLOS[caracter]
    if "0" <= caracter <= "9":
        return BASE_DIGITOS + (ord(caracter) - ord("0"))
    if "A" <= caracter <= "Z":
        return BASE_LETRAS + (ord(caracter) - ord("A"))
    if "a" <= caracter <= "z":
        return BASE_LETRAS + (ord(caracter) - ord("a"))
    return TILE_BLANCO


def caracteres_de_tiles(indices) -> list[str]:
    """Índice de tile -> carácter (para depurar carátulas y textos)."""
    inverso = {v: k for k, v in SIMBOLOS.items()}
    salida = []
    for indice in indices:
        if indice == TILE_BLANCO:
            salida.append(" ")
        elif BASE_DIGITOS <= indice < BASE_DIGITOS + 10:
            salida.append(chr(ord("0") + indice - BASE_DIGITOS))
        elif BASE_LETRAS <= indice < BASE_LETRAS + 26:
            salida.append(chr(ord("A") + indice - BASE_LETRAS))
        else:
            salida.append(inverso.get(indice, "?"))
    return salida
