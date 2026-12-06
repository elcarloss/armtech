"""ARMTech — catálogo, arcade y configuración del sitio.

Estructura del paquete:

- ``config``  : datos de la empresa y ajustes del sitio (data/empresa.json).
- ``catalog`` : catálogo de productos (data/productos.json) con búsqueda,
                filtrado por categoría y fichas de producto.
- ``arcade``  : registro de juegos DOS emulables (data/juegos.json).
"""

from . import arcade, catalog, config

__all__ = ["arcade", "catalog", "config"]
__version__ = "1.0.0"
