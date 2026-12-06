"""Configuración del sitio: datos de la empresa y ajustes globales.

Los datos de la empresa viven en ``data/empresa.json`` para que se puedan
editar sin tocar código. Todo lo que aparece en el pie de página, el hero y
el formulario de contacto se alimenta de ese archivo.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

DEFAULT_EMPRESA: dict[str, Any] = {
    "nombre": "ARMTech",
    "nombre_largo": "ARMTech Soluciones",
    "tagline": "Cómputo especializado que rinde donde otros no llegan",
    "descripcion": (
        "Venta e implementación de equipo de cómputo especializado: Boards ARM "
        "(Raspberry Pi, Orange Pi), routers y firewalls pfSense sobre x86 de "
        "bajos recursos, e infraestructura de inteligencia artificial local con "
        "chatbots a medida."
    ),
    "email": "contacto@armtech.mx",
    "telefono": "+52 668 000 0000",
    "whatsapp": "526680000000",
    "ubicacion": "Los Mochis, Sinaloa, México",
    "horario": "Lun a Vie 9:00 – 18:00 (GMT-7)",
    "redes": [
        {"nombre": "GitHub", "url": "https://github.com/", "icono": "github"},
        {"nombre": "LinkedIn", "url": "https://www.linkedin.com/", "icono": "linkedin"},
        {"nombre": "X", "url": "https://x.com/", "icono": "x"},
    ],
    "moneda": "MXN",
    "redes_sociales_titulo": "Síguenos",
}


@lru_cache(maxsize=1)
def _load_empresa() -> dict[str, Any]:
    """Lee ``data/empresa.json`` y lo mezcla con los valores por defecto."""
    ruta = DATA_DIR / "empresa.json"
    datos = dict(DEFAULT_EMPRESA)
    if ruta.exists():
        try:
            datos.update(json.loads(ruta.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            # Un JSON corrupto no debe tumbar el sitio: se usan los defaults.
            pass
    return datos


def empresa() -> dict[str, Any]:
    """Devuelve los datos de la empresa (copia superficial superficial)."""
    return dict(_load_empresa())


def categorias() -> list[dict[str, str]]:
    """Categorías del catálogo con su etiqueta y descripción."""
    return [
        {
            "slug": "sbc",
            "nombre": "Boards ARM",
            "icono": "sbc-board",
            "descripcion": (
                "Computadoras de placa única ARM: Raspberry Pi, Orange Pi, Radxa "
                "y Banana Pi. Silencio, bajo consumo y potencia real para "
                "automatización, domótica, servidores caseros y edge."
            ),
        },
        {
            "slug": "router",
            "nombre": "pfSense y redes",
            "icono": "router",
            "descripcion": (
                "Routers y firewalls pfSense sobre mini PCs x86 de bajos "
                "recursos, con 2 a 8 puertos GbE, VPN, IDS/IPS y alta "
                "disponibilidad configurada a medida."
            ),
        },
        {
            "slug": "ia",
            "nombre": "IA y accelerators",
            "icono": "ai-module",
            "descripcion": (
                "Kits de inteligencia artificial local: aceleradores NPU/GPU, "
                "servidores de inferencia y nodos listos para chatbots y RAG "
                "sin depender de la nube."
            ),
        },
        {
            "slug": "seguridad",
            "nombre": "Seguridad",
            "icono": "seguridad",
            "descripcion": (
                "Respuesta a incidentes sobre CrowdStrike Falcon Real Time "
                "Response: aislamiento remoto del equipo afectado y revisión "
                "de la cadena de ejecución."
            ),
        },
        {
            "slug": "accesorios",
            "nombre": "Accesorios",
            "icono": "accesorios",
            "descripcion": (
                "Fuentes, refrigeración activa, gabinetes metálicos, "
                "almacenamiento industrial y switches administrables para "
                "completar tu proyecto."
            ),
        },
        {
            "slug": "servicios",
            "nombre": "Servicios",
            "icono": "consulting",
            "descripcion": (
                "Implementación llave en mano: instalación de pfSense, "
                "despliegue de IA local, chatbots para WhatsApp o web y "
                "soporte con SLA."
            ),
        },
    ]


def catalogo_categorias() -> dict[str, dict[str, str]]:
    """Categorías indexadas por slug."""
    return {c["slug"]: c for c in categorias()}


def metricas() -> list[dict[str, str]]:
    """Cifras destacadas del hero."""
    return [
        {"valor": "6 TOPS", "etiqueta": "NPU RK3588 en nodo local"},
        {"valor": "< 15 W", "etiqueta": "Consumo típico de un board ARM"},
        {"valor": "99.99%", "etiqueta": "Disponibilidad en appliances pfSense"},
        {"valor": "24", "etiqueta": "Clásicos MSDOS jugables en el sitio"},
    ]


def seguridad() -> dict[str, Any]:
    """Alcance real de la línea de seguridad.

    Solo declaramos experiencia en CrowdStrike Real Time Response: aislamiento
    remoto y revisión de la cadena de ejecución. No damos asesoría en gestión
    de vulnerabilidades, gestión de privilegios, gestión de secretos ni acceso
    zero trust; esa aclaración forma parte del alcance que le decimos al
    cliente.
    """
    return {
        "plataforma": "CrowdStrike Falcon",
        "area": "Real Time Response",
        "titulo": "Contención de incidentes en el endpoint",
        "resumen": (
            "Cuando un equipo dispara una detección en Falcon, aislamos el host "
            "en caliente y reconstruimos qué pasó: qué proceso se lanzó, desde "
            "qué archivo, con qué argumentos y qué hizo después. Con esa "
            "información decides qué se recupera, qué se reconstruye y qué se "
            "reporta."
        ),
        "capacidades": [
            {
                "clave": "aislamiento",
                "titulo": "Aislamiento remoto",
                "detalle": (
                    "Separamos el equipo de la red sin que nadie viaje al sitio "
                    "y sin que el usuario cierre nada. El host sigue vivo, con "
                    "su memoria y su disco intactos, y tu equipo puede seguir "
                    "trabajando en el mientras."
                ),
                "puntos": [
                    "Contención en segundos, sin instalar nada en el cliente",
                    "El equipo permanece accesible para la investigación",
                    "Reintegración controlada cuando termina el análisis",
                ],
                "color": "acento",
            },
            {
                "clave": "cadena",
                "titulo": "Revisión de la cadena de ejecución",
                "detalle": (
                    "Recorremos la cadena completa: proceso, binario, línea de "
                    "comandos, archivos tocados, conexiones de red y "
                    "persistencia. Con eso distinguimos un binario legítimo de "
                    "una imitación y sabemos qué hay que limpiar y qué hay que "
                    "rotar."
                ),
                "puntos": [
                    "Árbol de procesos, línea de comandos y archivos afectados",
                    "Persistencia y conexiones salientes identificadas",
                    "Informe con el alcance real del incidente y qué rotar",
                ],
                "color": "acento-4",
            },
        ],
        "pasos": [
            {
                "titulo": "Detección",
                "texto": "Tu equipo recibe la alerta de Falcon y nos avisa. "
                         "Verificamos que sea un incidente real y no ruido.",
            },
            {
                "titulo": "Aislamiento",
                "texto": "Aislamos el host de la red de forma remota y "
                         "confirmamos que dejó de comunicarse.",
            },
            {
                "titulo": "Análisis",
                "texto": "Revisamos la cadena de ejecución completa sobre el "
                         "equipo ya aislado, sin prisa y sin contaminar.",
            },
            {
                "titulo": "Entrega",
                "texto": "Entregamos informe con el alcance real, los artefactos "
                         "implicados y las acciones de remediación pendientes.",
            },
        ],
        "alcance": (
            "Nuestro alcance en seguridad es Real Time Response. No damos "
            "asesoría ni operamos plataformas de gestión de vulnerabilidades, "
            "gestión de privilegios, gestión de secretos ni acceso zero trust: "
            "no es el área donde tenemos experiencia y preferimos recomendarte a "
            "quien sí la tiene. Tampoco somos reseller autorizado de CrowdStrike "
            "ni de ninguna otra plataforma: la licencia y el soporte los tienes "
            "tú con el fabricante."
        ),
    }
