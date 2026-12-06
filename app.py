"""ARMTech — sitio corporativo y arcade.

Sitio de venta e implementación de equipo de cómputo especializado (boards ARM,
routers pfSense sobre x86, nodos de IA) con un arcade de clásicos MSDOS
emulados en el navegador con js-dos.

Uso:
    python3 app.py                    # 0.0.0.0:5150
    python3 app.py --port 8080 --debug

Variables de entorno:
    PORT             Puerto de escucha (por defecto 5150).
    ARMTECH_SITIO    URL pública del sitio (para canonical y sitemap).
    SMTP_HOST        Si se define, el formulario de contacto envía correo.
    SMTP_PORT, SMTP_USER, SMTP_PASS, SMTP_DESTINO

Endpoints REST:
    GET  /api/health
    GET  /api/productos
    GET  /api/juegos
"""

from __future__ import annotations

import argparse
import hashlib
import logging
import os
import smtplib
import socket
from email.message import EmailMessage
from pathlib import Path

from flask import (
    Flask,
    abort,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from armtech import arcade, catalog, config

BASE_DIR = Path(__file__).resolve().parent

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger("armtech.web")

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False
app.secret_key = os.environ.get("ARMTECH_SECRET", os.urandom(24).hex())

ORDENES = {
    "relevancia": "Relevancia",
    "precio-asc": "Precio: menor a mayor",
    "precio-desc": "Precio: mayor a menor",
    "nombre": "Nombre (A-Z)",
}


# ---------- Helpers ----------
def _asset_version() -> str:
    """Huella corta del CSS/JS para romper caché en cada despliegue."""
    digests = []
    for carpeta in ("css", "js"):
        ruta = BASE_DIR / "static" / carpeta
        if not ruta.exists():
            continue
        for archivo in sorted(ruta.iterdir()):
            if archivo.is_file():
                digests.append(archivo.name)
                digests.append(str(archivo.stat().st_mtime_ns))
    if not digests:
        return "1"
    return hashlib.sha1("|".join(digests).encode()).hexdigest()[:10]


app.jinja_env.globals["asset_version"] = _asset_version
app.jinja_env.globals["empresa"] = config.empresa()
app.jinja_env.globals["categorias"] = config.categorias()
app.jinja_env.globals["metricas"] = config.metricas()
app.jinja_env.globals["ordenes"] = ORDENES
app.jinja_env.globals["catalog"] = catalog
app.jinja_env.globals["arcade"] = arcade
app.jinja_env.globals["seguridad"] = config.seguridad


def _sitio_url() -> str:
    return os.environ.get("ARMTECH_SITIO", request.url_root).rstrip("/")


@app.context_processor
def _contexto_global():
    return {
        "sitio_url": _sitio_url(),
        "anio_actual": __import__("datetime").datetime.now().year,
        "categorias_conteo": catalog.conteo_por_categoria(),
    }


def _num(value: str | None, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


# ---------- Páginas ----------
@app.route("/")
def home():
    productos = catalog.destacados(6)
    return render_template(
        "index.html",
        productos=productos,
        juegos=arcade.destacados(4),
        categorias=config.categorias(),
        consultas=arcade.buscar(consulta="", genero=""),
    )


@app.route("/catalogo")
def catalogo():
    consulta = (request.args.get("q") or "").strip()
    categoria = (request.args.get("categoria") or "").strip()
    orden = (request.args.get("orden") or "relevancia").strip()
    if orden not in ORDENES:
        orden = "relevancia"

    resultados = catalog.buscar(consulta=consulta, categoria=categoria, orden=orden)
    return render_template(
        "catalogo.html",
        productos=resultados,
        consulta=consulta,
        categoria=categoria,
        orden=orden,
        categorias=config.categorias(),
    )


@app.route("/catalogo/<slug>")
def producto_detalle(slug: str):
    producto = catalog.por_slug(slug)
    if producto is None:
        abort(404)
    return render_template(
        "producto.html",
        producto=producto,
        relacionados=catalog.relacionados(producto, 3),
    )


@app.route("/servicios")
def servicios():
    return render_template(
        "servicios.html",
        servicios=catalog.buscar(categoria="servicios"),
        categorias=config.categorias(),
    )


@app.route("/inteligencia-artificial")
def inteligencia_artificial():
    return render_template(
        "ia.html",
        productos=catalog.buscar(categoria="ia"),
        categorias=config.categorias(),
    )


@app.route("/seguridad")
def seguridad():
    return render_template(
        "seguridad.html",
        servicios=catalog.buscar(categoria="seguridad"),
        seg=config.seguridad(),
        categorias=config.categorias(),
    )


@app.route("/arcade")
def arcade_home():
    genero = (request.args.get("genero") or "").strip()
    consulta = (request.args.get("q") or "").strip()
    return render_template(
        "arcade.html",
        juegos=arcade.buscar(genero=genero, consulta=consulta),
        generos=arcade.generos(),
        genero=genero,
        consulta=consulta,
    )


@app.route("/arcade/nes")
def arcade_consola_nes():
    """Consola NES: el usuario carga su propia ROM en el navegador.

    El archivo se lee con la File API del navegador y se queda en el
    cliente: nunca se sube al servidor.
    """
    return render_template("consola_nes.html")


@app.route("/arcade/<slug>")
def arcade_juego(slug: str):
    juego = arcade.por_slug(slug)
    if juego is None:
        abort(404)
    return render_template(
        "juego.html",
        juego=juego,
        otros=[j for j in arcade.juegos() if j["slug"] != slug][:4],
    )


@app.route("/contacto", methods=["GET", "POST"])
def contacto():
    enviado = False
    error = None
    form = {
        "nombre": "",
        "email": "",
        "telefono": "",
        "empresa": "",
        "asunto": "Consulta general",
        "mensaje": "",
    }

    if request.method == "POST":
        form = {k: (request.form.get(k) or "").strip() for k in form}
        if not form["nombre"] or not form["email"] or not form["mensaje"]:
            error = "Nombre, correo y mensaje son obligatorios."
        elif "@" not in form["email"]:
            error = "El correo no parece válido."
        else:
            ok = _enviar_contacto(form)
            if ok is None:
                error = (
                    "No pudimos enviar el mensaje. Intenta escribirnos "
                    f"directamente a {config.empresa()['email']}."
                )
            else:
                enviado = True
                log.info(
                    "Contacto: %s <%s> — %s", form["nombre"], form["email"], form["asunto"]
                )

    return render_template(
        "contacto.html",
        form=form,
        enviado=enviado,
        error=error,
        productos_destacados=catalog.destacados(4),
    )


@app.route("/aviso-legal")
def aviso_legal():
    return render_template("legal.html", modo="aviso")


@app.route("/privacidad")
def privacidad():
    return render_template("legal.html", modo="privacidad")


# ---------- API ----------
@app.route("/api/health")
def api_health():
    return jsonify(
        {
            "ok": True,
            "servicio": "armtech",
            "host": socket.gethostname(),
            "productos": len(catalog.productos()),
            "juegos": len(arcade.juegos()),
        }
    )


@app.route("/api/productos")
def api_productos():
    categoria = (request.args.get("categoria") or "").strip()
    consulta = (request.args.get("q") or "").strip()
    return jsonify(
        {
            "total": len(catalog.buscar(consulta=consulta, categoria=categoria)),
            "productos": catalog.buscar(consulta=consulta, categoria=categoria),
        }
    )


@app.route("/api/juegos")
def api_juegos():
    return jsonify({"total": len(arcade.juegos()), "juegos": arcade.juegos()})


# ---------- Archivos estáticos ----------
@app.route("/robots.txt")
def robots():
    cuerpo = (
        "User-agent: *\n"
        "Allow: /\n"
        f"Sitemap: {_sitio_url()}/sitemap.xml\n"
    )
    return app.response_class(cuerpo, mimetype="text/plain")


@app.route("/sitemap.xml")
def sitemap():
    urls = [
        ("/", "1.0"),
        ("/catalogo", "0.9"),
        ("/servicios", "0.8"),
        ("/inteligencia-artificial", "0.8"),
        ("/seguridad", "0.8"),
        ("/arcade", "0.8"),
        ("/contacto", "0.6"),
        ("/aviso-legal", "0.3"),
        ("/privacidad", "0.3"),
    ]
    entradas = [
        f"<url><loc>{_sitio_url()}{ruta}</loc>"
        f"<changefreq>{freq}</changefreq></url>"
        for ruta, freq in urls
    ]
    for producto in catalog.productos():
        entradas.append(
            f"<url><loc>{_sitio_url()}/catalogo/{producto['slug']}</loc>"
            "<changefreq>0.5</changefreq></url>"
        )
    for juego in arcade.juegos():
        entradas.append(
            f"<url><loc>{_sitio_url()}/arcade/{juego['slug']}</loc>"
            "<changefreq>0.5</changefreq></url>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(entradas)
        + "</urlset>"
    )
    return app.response_class(xml, mimetype="application/xml")


@app.errorhandler(404)
def error_404(_e):
    return render_template("404.html"), 404


@app.errorhandler(500)
def error_500(_e):
    log.exception("Error interno")
    return render_template("500.html"), 500


# ---------- Envío del formulario ----------
def _enviar_contacto(form: dict[str, str]) -> bool | None:
    """Intenta enviar el mensaje por SMTP. Devuelve None si no hay SMTP."""
    host = os.environ.get("SMTP_HOST")
    if not host:
        log.info(
            "Contacto (sin SMTP, solo registro): %s <%s> | %s | %s",
            form["nombre"],
            form["email"],
            form["asunto"],
            form["mensaje"][:200],
        )
        return True

    destino = os.environ.get("SMTP_DESTINO", config.empresa()["email"])
    emisor = os.environ.get("SMTP_USER", destino)
    msg = EmailMessage()
    msg["Subject"] = f"[Sitio ARMTech] {form['asunto']} — {form['nombre']}"
    msg["From"] = emisor
    msg["To"] = destino
    msg.set_content(
        f"Nombre: {form['nombre']}\n"
        f"Correo: {form['email']}\n"
        f"Teléfono: {form['telefono'] or '—'}\n"
        f"Empresa: {form['empresa'] or '—'}\n"
        f"Asunto: {form['asunto']}\n\n"
        f"{form['mensaje']}\n"
    )

    try:
        with smtplib.SMTP(
            host,
            int(os.environ.get("SMTP_PORT", "587")),
            timeout=20,
        ) as smtp:
            smtp.starttls()
            usuario = os.environ.get("SMTP_USER")
            clave = os.environ.get("SMTP_PASS")
            if usuario and clave:
                smtp.login(usuario, clave)
            smtp.send_message(msg)
        return True
    except Exception as exc:  # noqa: BLE001 - no debe tumbar la web
        log.error("Fallo al enviar correo: %s", exc)
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Servidor del sitio ARMTech")
    parser.add_argument(
        "--host", default="0.0.0.0", help="Interfaz de escucha (por defecto 0.0.0.0)"
    )
    parser.add_argument(
        "--port", type=int, default=int(os.environ.get("PORT", "5150")),
        help="Puerto de escucha (por defecto 5150)",
    )
    parser.add_argument("--debug", action="store_true", help="Modo depuración")
    args = parser.parse_args()

    app.run(host=args.host, port=args.port, debug=args.debug, threaded=True)


if __name__ == "__main__":
    main()
