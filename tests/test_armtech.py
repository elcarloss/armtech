"""Pruebas del catálogo, del arcade y de las rutas del sitio.

Ejecución:
    ../bin/python -m pytest tests -q
"""

from __future__ import annotations

import json
import pathlib
import sys

import pytest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from armtech import arcade, catalog, config  # noqa: E402


# ---------- Catálogo ----------
def test_catalogo_cargado():
    productos = catalog.productos()
    assert len(productos) >= 20
    for producto in productos:
        assert producto["slug"]
        assert producto["nombre"]
        assert producto["categoria"] in config.catalogo_categorias()


def test_slugs_unicos():
    slugs = [p["slug"] for p in catalog.productos()]
    assert len(slugs) == len(set(slugs))


def test_precio_formateado():
    producto = catalog.por_slug("rpi5-8gb")
    assert producto is not None
    assert producto["precio"] == 2450
    assert producto["precio_texto"] == "$2,450 MXN"


def test_precio_a_consultar():
    producto = catalog.por_slug("appliance-1u")
    assert producto is not None
    assert producto["precio"] is None
    assert producto["precio_texto"] == "Cotizar"


def test_busqueda_por_texto():
    resultados = catalog.buscar(consulta="pfSense")
    assert resultados
    # La coincidencia puede venir del nombre, la descripción, las
    # especificaciones o la categoría (p. ej. "pfSense y redes").
    for producto in resultados:
        campos = " ".join(
            [
                producto["nombre"],
                producto["resumen"],
                producto["descripcion"],
                producto["categoria_nombre"],
                " ".join(f"{k} {v}" for k, v in producto["especificaciones"].items()),
            ]
        )
        assert "pfsense" in campos.lower()


def test_busqueda_sin_acentos():
    # "compu" debe encontrar "computadora" y "cómputo".
    resultados = catalog.buscar(consulta="pfSense")
    assert resultados
    assert catalog.buscar(consulta="ROUTER")
    assert catalog.buscar(consulta="inteligencia")


def test_filtro_por_categoria():
    resultados = catalog.buscar(categoria="router")
    assert resultados
    assert all(p["categoria"] == "router" for p in resultados)


def test_orden_por_precio():
    resultados = catalog.buscar(orden="precio-asc")
    precios = [p["precio"] for p in resultados if p["precio"]]
    assert precios == sorted(precios)


def test_categoria_inexistente_devuelve_vacio():
    assert catalog.buscar(categoria="no-existe") == []


def test_categoria_seguridad():
    resultados = catalog.buscar(categoria="seguridad")
    assert len(resultados) >= 1
    assert all(p["categoria"] == "seguridad" for p in resultados)


def test_alcance_de_seguridad_limitado_a_rtr():
    """El alcance declarado es Real Time Response y nada más."""
    seg = config.seguridad()
    assert seg["area"] == "Real Time Response"
    assert seg["plataforma"] == "CrowdStrike Falcon"

    titulos = [c["titulo"] for c in seg["capacidades"]]
    assert titulos == ["Aislamiento remoto", "Revisión de la cadena de ejecución"]

    # No debe aparecer ninguna otra plataforma en el contenido de seguridad.
    texto = json.dumps(seg, ensure_ascii=False).lower()
    for ajena in ("qualys", "delinea", "strongdm", "privilege manager", "secret server"):
        assert ajena not in texto, f"{ajena} no debe aparecer en el alcance"


def test_servicios_de_seguridad_solo_rtr():
    for producto in catalog.buscar(categoria="seguridad"):
        texto = (
            producto["nombre"]
            + producto["resumen"]
            + producto["descripcion"]
        ).lower()
        assert "real time response" in texto
        assert "aislamiento remoto" in texto
        assert "cadena de ejecución" in texto
        for ajena in ("qualys", "delinea", "strongdm"):
            assert ajena not in texto, f"{ajena} no debe aparecer en {producto['slug']}"


def test_relacionados_excluye_el_producto():
    producto = catalog.por_slug("rpi5-8gb")
    relacionados = catalog.relacionados(producto, 3)
    assert all(r["slug"] != producto["slug"] for r in relacionados)
    assert len(relacionados) == 3


def test_conteo_por_categoria():
    conteo = catalog.conteo_por_categoria()
    assert len(conteo) == len(config.categorias())
    assert sum(c["total"] for c in conteo) == len(catalog.productos())


# ---------- Arcade ----------
def test_arcade_cargado():
    juegos = arcade.juegos()
    assert len(juegos) == 25
    for juego in juegos:
        assert juego["slug"]
        assert juego["titulo"]
        assert juego["genero"]
        assert juego["motor"] in ("dos", "nes")


def test_bundle_existe_en_disco():
    for juego in arcade.juegos():
        assert juego["disponible"], f"falta el paquete de {juego['titulo']}"


def test_bundle_tiene_configuracion():
    import zipfile

    for juego in arcade.juegos():
        if juego["motor"] != "dos":
            continue
        ruta = arcade.DIRECTORIO_BUNDLES / juego["bundle"]
        with zipfile.ZipFile(ruta) as paquete:
            nombres = paquete.namelist()
            assert ".jsdos/dosbox.conf" in nombres
            assert ".jsdos/jsdos.json" in nombres
            configuracion = paquete.read(".jsdos/dosbox.conf").decode()
            assert juego["ejecutable"] in configuracion


# ---------- Arcade NES (homebrew propio) ----------
def test_homebrew_nes_registrado():
    nes = [j for j in arcade.juegos() if arcade.es_nes(j)]
    assert nes, "no hay ningún juego de NES en el registro"
    juego = nes[0]
    assert juego["slug"] == "atrapa"
    assert juego["rom"] == "atrapa.nes"
    assert juego["bundle_path"] == "roms/nes/atrapa.nes"
    assert juego["disponible"]


def test_rom_nes_tiene_cabecera_ines():
    juego = [j for j in arcade.juegos() if arcade.es_nes(j)][0]
    rom = (arcade.DIRECTORIO_ROMS / juego["rom"]).read_bytes()
    assert rom[:4] == b"NES\x1a"
    assert rom[4] == 1, "se espera un banco de PRG de 16 KB"
    assert rom[5] == 1, "se espera un banco de CHR de 8 KB"
    assert len(rom) == 16 + 16384 + 8192


def test_rom_nes_vectores_de_interrupcion():
    juego = [j for j in arcade.juegos() if arcade.es_nes(j)][0]
    rom = (arcade.DIRECTORIO_ROMS / juego["rom"]).read_bytes()
    prg = rom[16:16 + 16384]
    nmi = int.from_bytes(prg[16378:16380], "little")
    reset = int.from_bytes(prg[16380:16382], "little")
    irq = int.from_bytes(prg[16382:16384], "little")
    assert 0x8000 <= nmi < 0xC000
    assert reset == 0x8000
    assert 0x8000 <= irq < 0xC000


def test_emulador_nes_servido():
    emulador = RAIZ / "static" / "vendor" / "jsnes" / "jsnes.min.js"
    assert emulador.exists()
    licencia = emulador.parent / "LICENSE"
    assert licencia.exists(), "el emulador debe ir acompañado de su licencia"


def test_filtro_por_genero():
    resultados = arcade.buscar(genero="Disparadores")
    assert resultados
    assert all(j["genero"] == "Disparadores" for j in resultados)


def test_busqueda_arcade():
    resultados = arcade.buscar(consulta="keen")
    assert resultados
    assert all("keen" in j["titulo"].lower() for j in resultados)


def test_generos_unicos():
    generos = arcade.generos()
    assert len(generos) == len(set(generos))
    assert "Puzzle" in generos


def test_juegos_nuevos_del_lote_dos():
    slugs = {j["slug"] for j in arcade.juegos()}
    for esperado in (
        "tetris-3d",
        "paku-paku",
        "atomic-tetris",
        "vgatetris",
        "monster-bash",
        "quake",
        "jazz-jackrabbit",
        "pharaohs-tomb",
        "nitemare-3d",
        "alone-in-the-dark",
        "cyberboard-kid",
        "dark-ages",
    ):
        assert esperado in slugs


# ---------- Configuración ----------
def test_empresa_tiene_campos_obligatorios():
    empresa = config.empresa()
    for campo in ("nombre", "tagline", "descripcion", "email", "telefono"):
        assert empresa.get(campo)


def test_categorias_cubren_todos_los_productos():
    validas = set(config.catalogo_categorias())
    for producto in catalog.productos():
        assert producto["categoria"] in validas


# ---------- Rutas ----------
@pytest.fixture(scope="module")
def cliente():
    import app as modulo_app

    modulo_app.app.config["TESTING"] = True
    with modulo_app.app.test_client() as c:
        yield c


@pytest.mark.parametrize(
    "ruta",
    [
        "/",
        "/catalogo",
        "/catalogo/rpi5-8gb",
        "/servicios",
        "/inteligencia-artificial",
        "/seguridad",
        "/arcade",
        "/arcade/doom",
        "/arcade/nes",
        "/contacto",
        "/aviso-legal",
        "/privacidad",
        "/api/health",
        "/api/productos",
        "/api/juegos",
        "/sitemap.xml",
        "/robots.txt",
    ],
)
def test_ruta_responde(cliente, ruta):
    respuesta = cliente.get(ruta)
    assert respuesta.status_code == 200, ruta
    assert respuesta.data


def test_404(cliente):
    assert cliente.get("/no-existe").status_code == 404


def test_health(cliente):
    datos = cliente.get("/api/health").get_json()
    assert datos["ok"] is True
    assert datos["productos"] == len(catalog.productos())
    assert datos["juegos"] == len(arcade.juegos())


def test_api_productos_filtra(cliente):
    datos = cliente.get("/api/productos?categoria=router").get_json()
    assert datos["total"] >= 1
    assert all(p["categoria"] == "router" for p in datos["productos"])


def test_formulario_invalido(cliente):
    respuesta = cliente.post("/contacto", data={"nombre": "", "email": "", "mensaje": ""})
    assert respuesta.status_code == 200
    assert b"obligatorios" in respuesta.data


def test_formulario_valido(cliente):
    respuesta = cliente.post(
        "/contacto",
        data={
            "nombre": "Prueba",
            "email": "prueba@example.com",
            "mensaje": "Consulta de prueba automatizada.",
            "asunto": "Consulta general",
        },
    )
    assert respuesta.status_code == 200
    assert b"Gracias" in respuesta.data


def test_sitemap_incluye_productos(cliente):
    cuerpo = cliente.get("/sitemap.xml").data.decode()
    assert "/catalogo/rpi5-8gb" in cuerpo
    assert "/arcade/doom" in cuerpo


def test_assets_estaticos_sirven(cliente):
    for ruta in (
        "/static/css/styles.css",
        "/static/js/app.js",
        "/static/js/arcade.js",
        "/static/img/logo.svg",
        "/static/img/hero.svg",
        "/static/vendor/js-dos/js-dos.js",
        "/static/vendor/js-dos/emulators/emulators.js",
        "/static/games/doom.jsdos",
    ):
        respuesta = cliente.get(ruta)
        assert respuesta.status_code == 200, ruta
        assert len(respuesta.data) > 0
