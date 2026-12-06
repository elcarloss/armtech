"""Catálogo de productos: carga, búsqueda, filtrado y fichas.

Los productos viven en ``data/productos.json``. Este módulo no depende de
Flask, así que se puede probar de forma aislada (ver ``tests/``).
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

from .config import DATA_DIR, catalogo_categorias

ARCHIVO = DATA_DIR / "productos.json"


def _texto(valor: Any) -> str:
    """Normaliza cualquier valor a texto plano y sin acentos para comparar."""
    if valor is None:
        return ""
    return str(valor).strip().lower()


def _normaliza(valor: str) -> str:
    """Minúsculas sin acentos, para que la búsqueda sea tolerante."""
    import unicodedata

    texto = _texto(valor)
    descompuesto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in descompuesto if not unicodedata.combining(c))


@lru_cache(maxsize=1)
def _catalogo_crudo() -> tuple[dict[str, Any], ...]:
    if not ARCHIVO.exists():
        return ()
    try:
        datos = json.loads(ARCHIVO.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ()
    if not isinstance(datos, list):
        return ()
    return tuple(p for p in datos if isinstance(p, dict))


def _enriquecido(producto: dict[str, Any]) -> dict[str, Any]:
    """Agrega campos derivados (etiqueta de precio, slug, categoría, etc.)."""
    item = dict(producto)
    item.setdefault("id", "")
    item.setdefault("slug", item["id"])
    item.setdefault("nombre", "Producto")
    item.setdefault("categoria", "accesorios")
    item.setdefault("resumen", "")
    item.setdefault("precio", None)
    item.setdefault("precio_texto", "Cotizar")
    item.setdefault("imagen", "sbc-board")
    item.setdefault("especificaciones", {})
    item.setdefault("destacados", [])
    item.setdefault("marca", "")
    item.setdefault("sku", "")
    item.setdefault("badge", "")
    item.setdefault("destacado", False)
    item.setdefault("disponible", True)

    precio = item.get("precio")
    if isinstance(precio, (int, float)) and precio > 0:
        item["precio_texto"] = f"${precio:,.0f} MXN".replace(",", ",")
        item["precio_texto"] = "$" + f"{precio:,.0f}" + " MXN"
    else:
        item["precio_texto"] = "Cotizar"
        item["precio"] = None

    cat = catalogo_categorias().get(item["categoria"])
    item["categoria_nombre"] = cat["nombre"] if cat else "Otros"
    item["categoria_descripcion"] = cat["descripcion"] if cat else ""
    item["icono_categoria"] = cat["icono"] if cat else "sbc-board"
    return item


@lru_cache(maxsize=1)
def productos() -> tuple[dict[str, Any], ...]:
    """Catálogo completo enriquecido."""
    return tuple(_enriquecido(p) for p in _catalogo_crudo())


@lru_cache(maxsize=1)
def _indice() -> dict[str, dict[str, Any]]:
    return {p["slug"]: p for p in productos()}


def por_slug(slug: str) -> dict[str, Any] | None:
    """Devuelve un producto por su slug, o ``None``."""
    return _indice().get(slug)


def destacados(limite: int | None = None) -> list[dict[str, Any]]:
    """Productos marcados como destacados (para el home)."""
    lista = [p for p in productos() if p["destacado"]]
    return lista[:limite] if limite else lista


def relacionados(producto: dict[str, Any], limite: int = 3) -> list[dict[str, Any]]:
    """Productos de la misma categoría, excluidos el propio."""
    misma = [
        p
        for p in productos()
        if p["categoria"] == producto.get("categoria") and p["slug"] != producto.get("slug")
    ]
    otros = [p for p in productos() if p["categoria"] != producto.get("categoria")]
    return (misma + otros)[:limite]


def _coincide(producto: dict[str, Any], consulta: str) -> bool:
    """¿El producto contiene la consulta en alguno de sus campos indexables?"""
    if not consulta:
        return True
    q = _normaliza(consulta)
    campos: Iterable[Any] = (
        producto.get("nombre", ""),
        producto.get("marca", ""),
        producto.get("resumen", ""),
        producto.get("descripcion", ""),
        producto.get("sku", ""),
        producto.get("categoria_nombre", ""),
        " ".join(str(v) for v in (producto.get("destacados") or [])),
        " ".join(f"{k} {v}" for k, v in (producto.get("especificaciones") or {}).items()),
    )
    return any(q in _normaliza(c) for c in campos)


def buscar(
    consulta: str = "",
    categoria: str = "",
    orden: str = "relevancia",
) -> list[dict[str, Any]]:
    """Filtra y ordena el catálogo.

    ``orden`` admite: ``relevancia``, ``precio-asc``, ``precio-desc``,
    ``nombre`` y ``destacado``.
    """
    resultado = [p for p in productos() if _coincide(p, consulta)]

    if categoria and categoria != "todas":
        resultado = [p for p in resultado if p["categoria"] == categoria]

    def _precio(p: dict[str, Any]) -> float:
        return float(p["precio"]) if isinstance(p["precio"], (int, float)) else 0.0

    if orden == "precio-asc":
        resultado.sort(key=lambda p: (_precio(p) == 0, _precio(p)))
    elif orden == "precio-desc":
        resultado.sort(key=lambda p: (_precio(p) == 0, -_precio(p)))
    elif orden == "nombre":
        resultado.sort(key=lambda p: _texto(p["nombre"]))
    elif orden == "destacado":
        resultado.sort(key=lambda p: (not p["destacado"], _texto(p["nombre"])))
    else:
        resultado.sort(key=lambda p: (not p["destacado"], _texto(p["nombre"])))

    return resultado


def conteo_por_categoria() -> list[dict[str, Any]]:
    """Categorías con el número de productos de cada una."""
    conteo: dict[str, int] = {}
    for p in productos():
        conteo[p["categoria"]] = conteo.get(p["categoria"], 0) + 1
    filas = []
    for slug, cat in catalogo_categorias().items():
        filas.append({**cat, "slug": slug, "total": conteo.get(slug, 0)})
    return filas
