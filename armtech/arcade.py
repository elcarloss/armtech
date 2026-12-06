"""Registro del arcade: juegos emulables servidos desde el sitio.

Cada entrada de ``data/juegos.json`` describe un juego, el paquete que lo
empaqueta y los metadatos que se muestran en el sitio (año, género, controles,
descripción). Hay dos motores:

- ``dos``  — juegos MS-DOS: bundle ``.jsdos`` con DOSBox-X (js-dos).
- ``nes``  — juegos de NES: ROM ``.nes`` con el emulador jsNES.

Los bundles DOS se generan con ``scripts/build_games.py`` y el homebrew de NES
con ``scripts/build_nes_roms.py``.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from .config import DATA_DIR

ARCHIVO = DATA_DIR / "juegos.json"
DIRECTORIO_BUNDLES = Path(__file__).resolve().parent.parent / "static" / "games"
DIRECTORIO_ROMS = Path(__file__).resolve().parent.parent / "static" / "roms" / "nes"


@lru_cache(maxsize=1)
def _crudos() -> tuple[dict[str, Any], ...]:
    if not ARCHIVO.exists():
        return ()
    try:
        datos = json.loads(ARCHIVO.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ()
    if not isinstance(datos, list):
        return ()
    return tuple(j for j in datos if isinstance(j, dict))


def _enriquecido(juego: dict[str, Any]) -> dict[str, Any]:
    item = dict(juego)
    item.setdefault("id", "")
    item.setdefault("slug", item["id"])
    item.setdefault("titulo", "Juego")
    item.setdefault("anio", 1990)
    item.setdefault("genero", "Arcade")
    item.setdefault("descripcion", "")
    item.setdefault("controles", {})
    item.setdefault("bundle", f"{item['slug']}.jsdos")
    item.setdefault("ejecutable", "")
    item.setdefault("zip_origen", "")
    item.setdefault("aspecto", "4/3")
    item.setdefault("destacado", False)
    item.setdefault("sonido", True)
    # Motor de emulación: "dos" (js-dos) o "nes" (jsNES).
    item.setdefault("motor", "dos")
    item.setdefault("rom", "")
    item["caratula"] = f"img/juegos/{item['slug']}.svg"
    if item["motor"] == "nes":
        item["rom"] = item["rom"] or f"{item['slug']}.nes"
        item["bundle_path"] = f"roms/nes/{item['rom']}"
        item["disponible"] = (DIRECTORIO_ROMS / item["rom"]).exists()
    else:
        item["bundle_path"] = f"games/{item['bundle']}"
        item["disponible"] = (DIRECTORIO_BUNDLES / item["bundle"]).exists()
    return item


@lru_cache(maxsize=1)
def juegos() -> tuple[dict[str, Any], ...]:
    """Todos los juegos del arcade."""
    return tuple(_enriquecido(j) for j in _crudos())


@lru_cache(maxsize=1)
def _indice() -> dict[str, dict[str, Any]]:
    return {j["slug"]: j for j in juegos()}


def por_slug(slug: str) -> dict[str, Any] | None:
    """Juego por slug, o ``None``."""
    return _indice().get(slug)


def es_nes(juego: dict[str, Any]) -> bool:
    """¿El juego corre en el emulador de NES?"""
    return juego.get("motor") == "nes"


def destacados(limite: int | None = None) -> list[dict[str, Any]]:
    lista = [j for j in juegos() if j["destacado"]]
    return lista[:limite] if limite else lista


def generos() -> list[str]:
    """Géneros presentes en el arcade, ordenados alfabéticamente."""
    return sorted({str(j["genero"]) for j in juegos()})


def buscar(genero: str = "", consulta: str = "") -> list[dict[str, Any]]:
    """Filtra el arcade por género y/o texto libre."""
    import unicodedata

    def norm(texto: str) -> str:
        base = unicodedata.normalize("NFKD", str(texto).lower())
        return "".join(c for c in base if not unicodedata.combining(c))

    q = norm(consulta)
    salida = []
    for j in juegos():
        if genero and genero != "todos" and j["genero"] != genero:
            continue
        if q:
            campos = (
                j["titulo"],
                j["genero"],
                j["descripcion"],
                j.get("estudio", ""),
                str(j["anio"]),
            )
            if not any(q in norm(c) for c in campos):
                continue
        salida.append(j)
    return salida
