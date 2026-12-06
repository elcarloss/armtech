#!/usr/bin/env python3
"""Construye el homebrew de NES de ARMTech (``ATRAPA``).

El juego está escrito en 6502 (``scripts/nes/atrapa.asm``) y sus gráficos
se generan en ``scripts/nes/chrs.py``. Esta herramienta produce un iNES
válido en ``static/roms/nes/atrapa.nes``.

Requisitos: ``pip install py65`` (el ensamblador 6502) y Pillow (para la
fuente). Sólo hace falta al reconstruir el ROM: el sitio sirve el binario.

Uso:
    python3 scripts/build_nes_roms.py
    python3 scripts/build_nes_roms.py --preview /tmp/tiles.png
"""

from __future__ import annotations

import argparse
import pathlib
import sys

BASE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "scripts" / "nes"))

from chrs import construir_chr, vista_previa  # noqa: E402
from mini_asm import Ensamblador, ErrorEnsamblado  # noqa: E402

FUENTE = BASE / "scripts" / "nes" / "atrapa.asm"
DESTINO = BASE / "static" / "roms" / "nes" / "atrapa.nes"

ORIGEN_PRG = 0x8000
TAMANO_PRG = 16384


def cabecera_ines() -> bytes:
    """Cabecera iNES de 16 bytes (1 PRG de 16 KB, 1 CHR de 8 KB, mapper 0)."""
    return bytes(
        [
            0x4E, 0x45, 0x53, 0x1A,  # "NES\x1a"
            0x01,                      # 1 banco de PRG (16 KB)
            0x01,                      # 1 banco de CHR (8 KB)
            0x00,                      # mapper 0, espejo horizontal
            0x00,                      # sin batería, sin trainer
            0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        ]
    )


def construir_rom() -> bytes:
    ens = Ensamblador(origen=ORIGEN_PRG)
    ens.cargar_archivo(FUENTE)
    try:
        prg = ens.ensamblar()
    except ErrorEnsamblado as exc:
        raise SystemExit(f"Error de ensamblado: {exc}") from exc

    if len(prg) > TAMANO_PRG - 6:
        raise SystemExit(f"El programa no cabe en el PRG ({len(prg)} bytes)")

    # Los vectores del 6502 viven en las tres últimas posiciones del banco.
    nmi = ens._simbolos.get("NMI", 0)     # noqa: SLF001 - introspección puntual
    reset = ens._simbolos.get("RESET", 0)  # noqa: SLF001
    irq = ens._simbolos.get("IRQ", 0)      # noqa: SLF001

    relleno = TAMANO_PRG - 6 - len(prg)
    prg = prg + b"\xff" * relleno
    vectores = (
        nmi.to_bytes(2, "little")
        + reset.to_bytes(2, "little")
        + irq.to_bytes(2, "little")
    )
    return cabecera_ines() + prg + vectores + construir_chr()


def main() -> None:
    parser = argparse.ArgumentParser(description="Construye el ROM de NES de ARMTech")
    parser.add_argument("--salida", default=str(DESTINO), help="Ruta del ROM a escribir")
    parser.add_argument("--preview", help="Guarda un PNG con los tiles (depuración)")
    args = parser.parse_args()

    if args.preview:
        vista_previa(args.preview)
        print(f"[nes] vista previa de tiles en {args.preview}")

    rom = construir_rom()
    destino = pathlib.Path(args.salida)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(rom)
    print(f"[nes] {destino} ({len(rom)} bytes)")


if __name__ == "__main__":
    main()
