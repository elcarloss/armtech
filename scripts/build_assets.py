#!/usr/bin/env python3
"""Genera las ilustraciones SVG del sitio.

Todas las imágenes del sitio son vectores propios: se dibujan aquí con código,
sin dependencias externas ni problemas de licencia. Ejecutar:

    python3 scripts/build_assets.py

Salida:
    static/img/logo.svg
    static/img/hero.svg
    static/img/chatbot.svg
    static/img/vacio.svg
    static/img/productos/*.svg   (ilustración por familia de producto)
    static/img/<categoría>.svg    (iconos de línea de negocio)
"""

from __future__ import annotations

import pathlib

BASE = pathlib.Path(__file__).resolve().parent.parent
IMG = BASE / "static" / "img"
PROD = IMG / "productos"

# Paleta compartida con la hoja de estilos.
VERDE = "#2f8f4e"
VERDE_CLARO = "#48b368"
NARANJA = "#d96b28"
NARANJA_CLARO = "#f08a45"
ALUMINIO = "#98a3b5"
ALUMINIO_OSC = "#6c7688"
ACENTO = "#2fe0cf"
ACENTO2 = "#7c6cff"
ACENTO3 = "#ff8a4c"
TINTA = "#0d1424"
TINTA2 = "#182238"

GRADIENTES = """
  <defs>
    <linearGradient id="aluminio" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#c3ccdb"/>
      <stop offset="48%" stop-color="#8c96a8"/>
      <stop offset="100%" stop-color="#5d6879"/>
    </linearGradient>
    <linearGradient id="aluminio-osc" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#7b8598"/>
      <stop offset="100%" stop-color="#4a5464"/>
    </linearGradient>
    <linearGradient id="pcb-verde" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#3fa75f"/>
      <stop offset="100%" stop-color="#1f6b39"/>
    </linearGradient>
    <linearGradient id="pcb-naranja" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#ef8b45"/>
      <stop offset="100%" stop-color="#b8551d"/>
    </linearGradient>
    <linearGradient id="pantalla" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0a1226"/>
      <stop offset="100%" stop-color="#050912"/>
    </linearGradient>
    <linearGradient id="acento-linea" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{a}"/>
      <stop offset="50%" stop-color="{b}"/>
      <stop offset="100%" stop-color="{c}"/>
    </linearGradient>
    <radialGradient id="halo" cx="50%" cy="45%" r="55%">
      <stop offset="0%" stop-color="{a}" stop-opacity=".38"/>
      <stop offset="100%" stop-color="{a}" stop-opacity="0"/>
    </radialGradient>
  </defs>
""".format(a=ACENTO, b=ACENTO2, c=ACENTO3)


def svg(nombre: str, cuerpo: str, vista: str = "0 0 480 360") -> str:
    """Envuelve el cuerpo en un documento SVG completo."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vista}" '
        'role="img" fill="none">\n{grad}<g>{cuerpo}</g>\n</svg>\n'
    ).format(vista=vista, grad=GRADIENTES, cuerpo=cuerpo)


def halo(cx: float = 240, cy: float = 165, r: float = 165) -> str:
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#halo)"/>'


# --------------------------------------------------------------------------
# Hardware
# --------------------------------------------------------------------------
def pcb_comun(cuerpo_extra: str, color: str, color_claro: str, con_antena: bool = True) -> str:
    """Placa única genérica (estilo SBC)."""
    antena = ""
    if con_antena:
        antena = """
    <g stroke="{c}" stroke-width="5" stroke-linecap="round" fill="none" opacity=".9">
      <path d="M368 92 q46 -18 62 14"/>
      <path d="M368 112 q50 4 66 -28"/>
    </g>
    <circle cx="432" cy="104" r="7" fill="{c}" opacity=".85"/>
    <circle cx="436" cy="82" r="7" fill="{c}" opacity=".55"/>
""".format(c=color_claro)

    return """
  {halo}
  <g transform="translate(0,4)">
    <!-- pistas -->
    <g stroke="{c}" stroke-width="2.4" opacity=".55" fill="none" stroke-linecap="round">
      <path d="M84 122 h56 v34 h40"/>
      <path d="M84 152 h44 v52 h58"/>
      <path d="M104 238 h74 v-30"/>
      <path d="M300 128 h48"/>
      <path d="M300 158 h60 v34"/>
      <path d="M276 236 h44 v-44"/>
      <path d="M204 118 v-22"/>
      <path d="M204 254 v18"/>
    </g>

    <!-- placa -->
    <rect x="66" y="74" width="324" height="196" rx="16" fill="url(#pcb-{k})"
          stroke="{cc}" stroke-width="2.5"/>
    <rect x="78" y="86" width="300" height="172" rx="11" fill="none"
          stroke="{cc}" stroke-width="1" opacity=".45"/>

    <!-- SoC y memoria -->
    <rect x="186" y="126" width="78" height="78" rx="8" fill="#101a2c" stroke="{cc}" stroke-width="1.6"/>
    <rect x="200" y="140" width="50" height="50" rx="4" fill="#1c2a44"/>
    <text x="225" y="168" font-family="monospace" font-size="15" fill="{cc}" text-anchor="middle" opacity=".85">{chip}</text>
    <rect x="120" y="132" width="48" height="26" rx="4" fill="#16223a" stroke="{cc}" stroke-width="1.2"/>
    <rect x="282" y="132" width="44" height="26" rx="4" fill="#16223a" stroke="{cc}" stroke-width="1.2"/>
    <rect x="120" y="180" width="48" height="26" rx="4" fill="#16223a" stroke="{cc}" stroke-width="1.2"/>

    <!-- encabezado GPIO -->
    <g fill="#0b1220" stroke="{cc}" stroke-width="1.1">
      <rect x="92" y="236" width="184" height="20" rx="3"/>
    </g>
    <g fill="{cc}" opacity=".8">
      {pines}
    </g>

    <!-- puertos -->
    <rect x="62" y="96" width="24" height="44" rx="4" fill="#0e1728" stroke="{cc}" stroke-width="1.4"/>
    <rect x="62" y="150" width="24" height="44" rx="4" fill="#0e1728" stroke="{cc}" stroke-width="1.4"/>
    <rect x="62" y="204" width="24" height="44" rx="4" fill="#0e1728" stroke="{cc}" stroke-width="1.4"/>
    <rect x="356" y="98" width="34" height="30" rx="4" fill="#0e1728" stroke="{cc}" stroke-width="1.4"/>
    <rect x="356" y="140" width="34" height="30" rx="4" fill="#0e1728" stroke="{cc}" stroke-width="1.4"/>
    <rect x="330" y="200" width="60" height="48" rx="5" fill="#0e1728" stroke="{cc}" stroke-width="1.4"/>

    <!-- LED y condensadores -->
    <circle cx="352" cy="238" r="6" fill="{ac}" opacity=".95"/>
    <circle cx="330" cy="238" r="5" fill="{a3}" opacity=".8"/>
    <g fill="#1b2740">
      <rect x="100" y="96" width="12" height="22" rx="3"/>
      <rect x="120" y="96" width="12" height="22" rx="3"/>
      <rect x="290" y="212" width="12" height="22" rx="3"/>
    </g>
    {extra}
    {antena}
  </g>
""".format(
        c=color_claro,
        cc="#0b1220",
        k="verde" if color == VERDE else "naranja",
        chip="",
        pines="".join(
            f'<circle cx="{100 + i * 12}" cy="246" r="2.6"/>' for i in range(15)
        ),
        extra=cuerpo_extra,
        antena=antena,
        ac=ACENTO,
        a3=ACENTO3,
        halo=halo(),
    )


def sbc_board() -> str:
    extra = """
    <text x="228" y="170" font-family="monospace" font-size="13" fill="#7fd9a0"
          text-anchor="middle" opacity=".9">ARM</text>
    <rect x="196" y="92" width="58" height="16" rx="3" fill="#16223a" stroke="#0b1220" stroke-width="1"/>
    <g fill="#0b1220">
      <rect x="146" y="212" width="26" height="16" rx="3"/>
      <rect x="290" y="150" width="24" height="16" rx="3"/>
    </g>
"""
    return svg("sbc-board", pcb_comun(extra, VERDE, VERDE_CLARO))


def orange_pi() -> str:
    extra = """
    <text x="228" y="170" font-family="monospace" font-size="13" fill="#ffd0a8"
          text-anchor="middle" opacity=".9">RK</text>
    <rect x="176" y="86" width="104" height="20" rx="4" fill="#231a12" stroke="#3a2415" stroke-width="1"/>
    <g fill="#231a12">
      <rect x="186" y="200" width="78" height="24" rx="4"/>
      <rect x="140" y="110" width="30" height="18" rx="3"/>
    </g>
    <text x="225" y="218" font-family="monospace" font-size="9" fill="#ffd0a8"
          text-anchor="middle" opacity=".8">M.2 NVMe</text>
"""
    return svg("orange-pi", pcb_comun(extra, NARANJA, NARANJA_CLARO))


def mini_pc() -> str:
    return svg(
        "mini-pc",
        """
  {halo}
  <!-- disipador pasivo -->
  <rect x="118" y="96" width="244" height="132" rx="12" fill="url(#aluminio)"
        stroke="#5d6879" stroke-width="2"/>
  <g stroke="#6c7688" stroke-width="2" opacity=".85">
    <path d="M140 108 v108 M164 108 v108 M188 108 v108 M212 108 v108
             M236 108 v108 M260 108 v108 M284 108 v108 M308 108 v108 M332 108 v108"/>
  </g>
  <rect x="118" y="96" width="244" height="26" rx="12" fill="#b9c3d3" opacity=".55"/>

  <!-- frente con puertos -->
  <rect x="104" y="228" width="272" height="62" rx="10" fill="url(#aluminio-osc)"
        stroke="#414b5b" stroke-width="2"/>
  <g fill="#0b1220" stroke="#aeb8c8" stroke-width="1.3">
    <rect x="124" y="248" width="42" height="24" rx="3"/>
    <rect x="176" y="248" width="42" height="24" rx="3"/>
    <rect x="228" y="248" width="42" height="24" rx="3"/>
    <rect x="280" y="248" width="42" height="24" rx="3"/>
  </g>
  <g fill="{ac}" opacity=".95">
    <circle cx="345" cy="248" r="4.5"/>
    <circle cx="345" cy="264" r="4.5" opacity=".6"/>
  </g>

  <!-- patas -->
  <rect x="132" y="290" width="34" height="10" rx="4" fill="#3b4453"/>
  <rect x="314" y="290" width="34" height="10" rx="4" fill="#3b4453"/>
""".format(halo=halo(), ac=ACENTO),
    )


def router() -> str:
    return svg(
        "router",
        """
  {halo}
  <!-- antenas -->
  <g stroke="url(#aluminio)" stroke-width="9" stroke-linecap="round">
    <path d="M150 116 L104 56"/>
    <path d="M330 116 L376 56"/>
  </g>
  <g fill="#4a5464">
    <rect x="96" y="46" width="16" height="16" rx="4"/>
    <rect x="368" y="46" width="16" height="16" rx="4"/>
  </g>

  <!-- cuerpo -->
  <rect x="116" y="104" width="248" height="130" rx="18" fill="url(#aluminio)"
        stroke="#5d6879" stroke-width="2"/>
  <rect x="116" y="104" width="248" height="40" rx="18" fill="#b9c3d3" opacity=".4"/>
  <g fill="url(#aluminio-osc)" stroke="#414b5b" stroke-width="1.6">
    <rect x="140" y="170" width="40" height="26" rx="4"/>
    <rect x="190" y="170" width="40" height="26" rx="4"/>
    <rect x="240" y="170" width="40" height="26" rx="4"/>
    <rect x="290" y="170" width="40" height="26" rx="4"/>
  </g>
  <g fill="{ac}">
    <circle cx="160" cy="126" r="5"/><circle cx="182" cy="126" r="5" opacity=".7"/>
    <circle cx="204" cy="126" r="5" opacity=".5"/><circle cx="226" cy="126" r="5" opacity=".35"/>
  </g>
  <g fill="{a3}">
    <circle cx="310" cy="126" r="5"/>
  </g>
  <text x="240" y="222" font-family="monospace" font-size="13" fill="#e8eefc"
        text-anchor="middle" opacity=".75">pfSense</text>
""".format(halo=halo(), ac=ACENTO, a3=ACENTO3),
    )


def rack() -> str:
    return svg(
        "rack",
        """
  {halo}
  <rect x="52" y="112" width="376" height="132" rx="10" fill="url(#aluminio-osc)"
        stroke="#414b5b" stroke-width="2"/>
  <rect x="52" y="112" width="376" height="26" rx="10" fill="#7b8598" opacity=".55"/>

  <!-- asas -->
  <rect x="66" y="128" width="16" height="46" rx="4" fill="#39424f"/>
  <rect x="398" y="128" width="16" height="46" rx="4" fill="#39424f"/>

  <!-- puertos -->
  <g fill="#0b1220" stroke="#aeb8c8" stroke-width="1.3">
    {puertos}
  </g>
  <!-- indicadores -->
  <g fill="{ac}">
    <circle cx="352" cy="132" r="4"/>
    <circle cx="366" cy="132" r="4" opacity=".55"/>
  </g>
  <g fill="{a3}"><circle cx="352" cy="224" r="4"/></g>

  <!-- ventiladores -->
  <g fill="none" stroke="#aeb8c8" stroke-width="1.6" opacity=".75">
    <circle cx="92" cy="192" r="20"/>
    <path d="M92 172 v40 M72 192 h40 M78 178 l28 28 M106 178 l-28 28"/>
  </g>

  <!-- etiqueta -->
  <text x="240" y="196" font-family="monospace" font-size="12" fill="#d5dceb"
        text-anchor="middle" opacity=".6">1U · 8x GbE</text>
""".format(
            halo=halo(),
            ac=ACENTO,
            a3=ACENTO3,
            puertos="".join(
                f'<rect x="{136 + i * 24}" y="176" width="19" height="30" rx="3"/>'
                for i in range(8)
            ),
        ),
    )


def ai_module() -> str:
    return svg(
        "ai-module",
        """
  {halo}
  <!-- tarjeta M.2 -->
  <rect x="88" y="140" width="304" height="86" rx="9" fill="url(#pcb-verde)"
        stroke="{vc}" stroke-width="2"/>
  <!-- disipador -->
  <rect x="120" y="104" width="160" height="42" rx="8" fill="url(#aluminio)"
        stroke="#5d6879" stroke-width="1.8"/>
  <g stroke="#6c7688" stroke-width="2" opacity=".8">
    <path d="M138 110 v30 M158 110 v30 M178 110 v30 M198 110 v30 M218 110 v30 M238 110 v30 M258 110 v30"/>
  </g>
  <!-- chip NPU -->
  <rect x="190" y="152" width="76" height="60" rx="8" fill="#101a2c" stroke="{vc}" stroke-width="1.6"/>
  <rect x="204" y="166" width="48" height="32" rx="4" fill="#1c2a44"/>
  <text x="228" y="186" font-family="monospace" font-size="13" fill="{ac}"
        text-anchor="middle">NPU</text>
  <text x="228" y="228" font-family="monospace" font-size="10" fill="{vc}"
        text-anchor="middle" opacity=".9">6 TOPS</text>
  <!-- conector -->
  <g fill="#0b1220" stroke="{vc}" stroke-width="1.2">
    <rect x="300" y="152" width="76" height="20" rx="3"/>
    <rect x="300" y="180" width="76" height="20" rx="3"/>
  </g>
  <g fill="{ac}" opacity=".9">
    <circle cx="112" cy="183" r="5"/>
  </g>
""".format(halo=halo(), vc=VERDE_CLARO, ac=ACENTO),
    )


def jetson() -> str:
    return svg(
        "jetson",
        """
  {halo}
  <!-- disipador grande -->
  <rect x="140" y="86" width="200" height="118" rx="12" fill="url(#aluminio)"
        stroke="#5d6879" stroke-width="2"/>
  <g stroke="#6c7688" stroke-width="2.4" opacity=".8">
    <path d="M158 96 v98 M180 96 v98 M202 96 v98 M224 96 v98
             M246 96 v98 M268 96 v98 M290 96 v98 M312 96 v98"/>
  </g>
  <!-- módulo -->
  <rect x="160" y="204" width="160" height="46" rx="7" fill="url(#pcb-verde)"
        stroke="{vc}" stroke-width="2"/>
  <rect x="176" y="216" width="58" height="22" rx="4" fill="#0e1728" stroke="{vc}" stroke-width="1.2"/>
  <rect x="244" y="216" width="58" height="22" rx="4" fill="#0e1728" stroke="{vc}" stroke-width="1.2"/>
  <!-- conectores -->
  <g fill="#0b1220" stroke="{vc}" stroke-width="1.2">
    <rect x="120" y="210" width="30" height="20" rx="3"/>
    <rect x="330" y="210" width="30" height="20" rx="3"/>
  </g>
  <!-- ventilador -->
  <g>
    <circle cx="240" cy="128" r="40" fill="#2b3341" stroke="#5d6879" stroke-width="2"/>
    <g fill="#8c96a8" opacity=".9">
      <path d="M240 128 c0 -22 12 -34 30 -30 -14 12 -18 22 -14 36z"/>
      <path d="M240 128 c22 0 34 12 30 30 -12 -14 -22 -18 -36 -14z"/>
      <path d="M240 128 c0 22 -12 34 -30 30 14 -12 18 -22 14 -36z"/>
      <path d="M240 128 c-22 0 -34 -12 -30 -30 12 14 22 18 36 14z"/>
    </g>
    <circle cx="240" cy="128" r="9" fill="#5d6879"/>
  </g>
  <text x="240" y="278" font-family="monospace" font-size="11" fill="{vc}"
        text-anchor="middle" opacity=".85">40 TOPS INT8</text>
""".format(halo=halo(), vc=VERDE_CLARO),
    )


def psu() -> str:
    return svg(
        "psu",
        """
  {halo}
  <!-- ladrillo -->
  <rect x="128" y="96" width="224" height="150" rx="20" fill="url(#aluminio)"
        stroke="#5d6879" stroke-width="2"/>
  <rect x="128" y="96" width="224" height="42" rx="20" fill="#b9c3d3" opacity=".45"/>
  <text x="240" y="150" font-family="monospace" font-size="15" fill="#2a3341"
        text-anchor="middle" opacity=".75">27W</text>
  <!-- usb-c -->
  <rect x="330" y="152" width="26" height="26" rx="7" fill="#0b1220" stroke="#aeb8c8" stroke-width="1.4"/>
  <!-- salida de energia -->
  <g stroke="{ac}" stroke-width="3.4" fill="none" stroke-linecap="round" opacity=".85">
    <path d="M352 164 q34 10 30 42"/>
  </g>
  <circle cx="380" cy="208" r="8" fill="{ac}" opacity=".8"/>
  <!-- etiqueta -->
  <rect x="156" y="186" width="120" height="42" rx="6" fill="#0e1728" opacity=".85"/>
  <g fill="#8fb8d8" opacity=".8">
    <rect x="168" y="198" width="88" height="5" rx="2.5"/>
    <rect x="168" y="210" width="60" height="5" rx="2.5"/>
  </g>
  <g fill="{a3}" opacity=".9"><circle cx="164" cy="122" r="4"/></g>
""".format(halo=halo(), ac=ACENTO, a3=ACENTO3),
    )


def cooling() -> str:
    return svg(
        "cooling",
        """
  {halo}
  <!-- aletas -->
  <g fill="url(#aluminio)" stroke="#5d6879" stroke-width="1.6">
    {aletas}
  </g>
  <!-- ventilador -->
  <g>
    <circle cx="240" cy="206" r="72" fill="#242c3a" stroke="#5d6879" stroke-width="2.5"/>
    <g fill="#8c96a8" opacity=".92">
      <path d="M240 206 c0 -34 18 -52 46 -46 -22 18 -28 34 -22 56z"/>
      <path d="M240 206 c34 0 52 18 46 46 -18 -22 -34 -28 -56 -22z"/>
      <path d="M240 206 c0 34 -18 52 -46 46 22 -18 28 -34 22 -56z"/>
      <path d="M240 206 c-34 0 -52 -18 -46 -46 18 22 34 28 56 22z"/>
    </g>
    <circle cx="240" cy="206" r="14" fill="#5d6879"/>
  </g>
  <!-- base -->
  <rect x="150" y="268" width="180" height="22" rx="6" fill="url(#aluminio-osc)" stroke="#414b5b" stroke-width="1.6"/>
  <g fill="{ac}" opacity=".9"><circle cx="170" cy="279" r="4"/></g>
""".format(
            halo=halo(),
            ac=ACENTO,
            aletas="".join(
                f'<rect x="{160 + i * 20}" y="84" width="11" height="70" rx="3"/>'
                for i in range(9)
            ),
        ),
    )


def storage() -> str:
    return svg(
        "storage",
        """
  {halo}
  <!-- tarjeta -->
  <rect x="150" y="110" width="180" height="140" rx="12" fill="url(#pcb-naranja)"
        stroke="#8f4117" stroke-width="2"/>
  <g fill="#f5c9a5" opacity=".55">
    <rect x="166" y="126" width="88" height="12" rx="6"/>
    <rect x="166" y="146" width="120" height="8" rx="4"/>
    <rect x="166" y="160" width="96" height="8" rx="4"/>
  </g>
  <!-- chips -->
  <g fill="#3a2415" opacity=".85">
    <rect x="166" y="184" width="34" height="26" rx="4"/>
    <rect x="208" y="184" width="34" height="26" rx="4"/>
    <rect x="250" y="184" width="34" height="26" rx="4"/>
  </g>
  <text x="240" y="238" font-family="monospace" font-size="16" fill="#2a1408"
        text-anchor="middle" opacity=".85">128GB</text>
  <!-- contactos -->
  <g fill="#c9b28a">
    {contactos}
  </g>
  <g fill="{a3}" opacity=".85"><circle cx="176" cy="124" r="4"/></g>
""".format(
            halo=halo(),
            a3=ACENTO3,
            contactos="".join(
                f'<rect x="{168 + i * 11}" y="250" width="6" height="16" rx="2"/>'
                for i in range(14)
            ),
        ),
    )


def switch() -> str:
    return svg(
        "switch",
        """
  {halo}
  <rect x="58" y="122" width="364" height="116" rx="12" fill="url(#aluminio-osc)"
        stroke="#414b5b" stroke-width="2"/>
  <g fill="#0b1220" stroke="#aeb8c8" stroke-width="1.3">
    {puertos}
  </g>
  <g fill="#0b1220" stroke="#aeb8c8" stroke-width="1.3">
    <rect x="356" y="142" width="52" height="18" rx="3"/>
    <rect x="356" y="170" width="52" height="18" rx="3"/>
  </g>
  <g fill="{ac}">
    <circle cx="76" cy="134" r="4"/><circle cx="92" cy="134" r="4" opacity=".7"/>
    <circle cx="108" cy="134" r="4" opacity=".45"/>
  </g>
  <text x="240" y="228" font-family="monospace" font-size="11" fill="#c3ccdb"
        text-anchor="middle" opacity=".6">8x GbE + 2x SFP+</text>
""".format(
            halo=halo(),
            ac=ACENTO,
            puertos="".join(
                f'<rect x="{78 + i * 34}" y="156" width="28" height="34" rx="3"/>'
                for i in range(8)
            ),
        ),
    )


def seguridad() -> str:
    """Escudo con llave, nodos y conexiones: identidad y acceso."""
    return svg(
        "seguridad",
        """
  {halo}
  <!-- nodos conectados -->
  <g stroke="{a2}" stroke-width="1.8" opacity=".55" fill="none" stroke-dasharray="5 7">
    <path d="M240 196 L120 108 M240 196 L360 108 M240 196 L120 274 M240 196 L360 274"/>
  </g>
  <g fill="#0f1728" stroke="{a2}" stroke-width="2">
    <circle cx="120" cy="108" r="14"/>
    <circle cx="360" cy="108" r="14"/>
    <circle cx="120" cy="274" r="14"/>
    <circle cx="360" cy="274" r="14"/>
  </g>
  <g fill="{a2}" opacity=".85">
    <circle cx="120" cy="108" r="5"/>
    <circle cx="360" cy="108" r="5"/>
    <circle cx="120" cy="274" r="5"/>
    <circle cx="360" cy="274" r="5"/>
  </g>

  <!-- escudo -->
  <path d="M240 66 L344 108 v74 c0 54 -42 88 -104 112 -62 -24 -104 -58 -104 -112 v-74 z"
        fill="url(#aluminio)" stroke="#5d6879" stroke-width="2.5"/>
  <path d="M240 66 L344 108 v74 c0 54 -42 88 -104 112 -62 -24 -104 -58 -104 -112 v-74 z"
        fill="none" stroke="{a}" stroke-width="2" opacity=".5"/>

  <!-- candado -->
  <rect x="204" y="182" width="72" height="58" rx="12" fill="#0b1220"/>
  <path d="M220 182 v-18 a20 20 0 0 1 40 0 v18" fill="none" stroke="{a}"
        stroke-width="7" stroke-linecap="round"/>
  <circle cx="240" cy="206" r="9" fill="{a}"/>
  <rect x="236" y="206" width="8" height="18" rx="4" fill="{a}"/>

  <!--(linea de escaneo) -->
  <g stroke="{a3}" stroke-width="3" stroke-linecap="round" opacity=".8">
    <path d="M172 146 h20 M288 146 h20 M172 268 h20 M288 268 h20"/>
  </g>
""".format(halo=halo(), a=ACENTO, a2=ACENTO2, a3=ACENTO3),
    )


def consulting() -> str:
    return svg(
        "consulting",
        """
  {halo}
  <!-- servidor -->
  <rect x="72" y="140" width="150" height="140" rx="10" fill="url(#aluminio-osc)"
        stroke="#414b5b" stroke-width="2"/>
  <g fill="#0b1220" stroke="#aeb8c8" stroke-width="1.2">
    <rect x="88" y="160" width="118" height="22" rx="3"/>
    <rect x="88" y="192" width="118" height="22" rx="3"/>
    <rect x="88" y="224" width="118" height="22" rx="3"/>
  </g>
  <g fill="{ac}">
    <circle cx="204" cy="171" r="3.5"/><circle cx="204" cy="203" r="3.5" opacity=".7"/>
    <circle cx="204" cy="235" r="3.5" opacity=".45"/>
  </g>

  <!-- persona -->
  <circle cx="318" cy="132" r="30" fill="url(#aluminio)"/>
  <path d="M272 268c0-34 20-56 46-56s46 22 46 56z" fill="url(#aluminio)"/>
  <g stroke="{ac}" stroke-width="5" fill="none" stroke-linecap="round" opacity=".9">
    <path d="M262 218 q-24 6 -30 30"/>
  </g>
  <!-- engranaje -->
  <g transform="translate(360,206)" fill="{a3}" opacity=".9">
    <circle cx="0" cy="0" r="26"/>
    <g fill="#0b1220">
      <circle cx="0" cy="0" r="9"/>
    </g>
    {dientes}
  </g>
""".format(
            halo=halo(),
            ac=ACENTO,
            a3=ACENTO3,
            dientes="".join(
                f'<rect x="-4" y="-32" width="8" height="12" rx="2" transform="rotate({i * 45})"/>'
                for i in range(8)
            ),
        ),
    )


def accesorios() -> str:
    return svg(
        "accesorios",
        """
  {halo}
  <!-- caja de herramientas -->
  <rect x="86" y="168" width="308" height="130" rx="14" fill="url(#aluminio-osc)"
        stroke="#414b5b" stroke-width="2"/>
  <rect x="86" y="168" width="308" height="34" rx="14" fill="#7b8598" opacity=".55"/>
  <rect x="196" y="160" width="88" height="20" rx="10" fill="#414b5b"/>
  <!-- particiones -->
  <g stroke="#3b4453" stroke-width="2">
    <path d="M186 202 v96 M294 202 v96"/>
  </g>
  <!-- piezas -->
  <g>
    <rect x="106" y="222" width="62" height="42" rx="5" fill="#16223a" stroke="{vc}" stroke-width="1.4"/>
    <rect x="206" y="222" width="70" height="42" rx="5" fill="#0e1728" stroke="{ac}" stroke-width="1.4"/>
    <circle cx="316" cy="242" r="22" fill="#0e1728" stroke="{a3}" stroke-width="1.4"/>
  </g>
  <g fill="{ac}" opacity=".9"><circle cx="330" cy="242" r="4"/></g>
  <g fill="{vc}" opacity=".9"><rect x="116" y="234" width="42" height="6" rx="3"/><rect x="116" y="246" width="28" height="6" rx="3"/></g>
""".format(halo=halo(), vc=VERDE_CLARO, ac=ACENTO, a3=ACENTO3),
    )


# --------------------------------------------------------------------------
# Marca, hero y gráficos de sección
# --------------------------------------------------------------------------
def logo() -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img">\n'
        '  <defs>\n'
        '    <linearGradient id="lg" x1="0" y1="0" x2="1" y2="1">\n'
        '      <stop offset="0%" stop-color="#2fe0cf"/>\n'
        '      <stop offset="55%" stop-color="#7c6cff"/>\n'
        '      <stop offset="100%" stop-color="#ff8a4c"/>\n'
        '    </linearGradient>\n'
        '  </defs>\n'
        '  <rect x="4" y="4" width="56" height="56" rx="16" fill="url(#lg)"/>\n'
        '  <g stroke="#04121a" stroke-width="3.2" stroke-linecap="round" opacity=".85">\n'
        '    <path d="M18 20v10M18 40v10M14 25h8M14 45h8"/>\n'
        '    <path d="M46 20v10M46 40v10M42 25h8M42 45h8"/>\n'
        '    <path d="M24 32h16"/>\n'
        '  </g>\n'
        '  <rect x="24" y="22" width="16" height="20" rx="5" fill="#04121a" opacity=".9"/>\n'
        '  <g fill="#04121a" opacity=".55">\n'
        '    <circle cx="28" cy="28" r="1.6"/><circle cx="36" cy="28" r="1.6"/>\n'
        '    <circle cx="28" cy="36" r="1.6"/><circle cx="36" cy="36" r="1.6"/>\n'
        '  </g>\n'
        '</svg>\n'
    )


def hero() -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 560" role="img" fill="none">\n'
        '  <defs>\n'
        '    <linearGradient id="hg" x1="0" y1="0" x2="1" y2="1">\n'
        '      <stop offset="0%" stop-color="#2fe0cf"/>\n'
        '      <stop offset="55%" stop-color="#7c6cff"/>\n'
        '      <stop offset="100%" stop-color="#ff8a4c"/>\n'
        '    </linearGradient>\n'
        '    <linearGradient id="hb" x1="0" y1="0" x2="1" y2="1">\n'
        '      <stop offset="0%" stop-color="#3fa75f"/>\n'
        '      <stop offset="100%" stop-color="#1f6b39"/>\n'
        '    </linearGradient>\n'
        '    <radialGradient id="hhalo" cx="50%" cy="50%" r="50%">\n'
        '      <stop offset="0%" stop-color="#2fe0cf" stop-opacity=".35"/>\n'
        '      <stop offset="100%" stop-color="#2fe0cf" stop-opacity="0"/>\n'
        '    </radialGradient>\n'
        '  </defs>\n'
        '  <circle cx="280" cy="280" r="250" fill="url(#hhalo)"/>\n'
        '  <circle cx="280" cy="280" r="196" stroke="url(#hg)" stroke-width="1.4" opacity=".38"/>\n'
        '  <circle cx="280" cy="280" r="150" stroke="url(#hg)" stroke-width="1.4" opacity=".25"/>\n'
        '  <circle cx="280" cy="280" r="222" stroke="url(#hg)" stroke-width="2" opacity=".18" '
        'stroke-dasharray="5 14"/>\n'
        '\n'
        '  <!-- placa principal -->\n'
        '  <g transform="translate(96,168) rotate(-9)">\n'
        '    <rect x="0" y="0" width="250" height="164" rx="14" fill="url(#hb)" '
        'stroke="#48b368" stroke-width="2"/>\n'
        '    <rect x="86" y="46" width="72" height="72" rx="8" fill="#101a2c" stroke="#48b368" stroke-width="1.5"/>\n'
        '    <rect x="99" y="59" width="46" height="46" rx="4" fill="#1c2a44"/>\n'
        '    <text x="122" y="86" font-family="monospace" font-size="13" fill="#7fd9a0" '
        'text-anchor="middle">ARM</text>\n'
        '    <rect x="30" y="126" width="140" height="16" rx="3" fill="#0b1220"/>\n'
        '    <g fill="#48b368">\n'
        + "".join(f'      <circle cx="{44 + i * 11}" cy="134" r="2.4"/>\n' for i in range(12))
        + '    </g>\n'
        '    <rect x="-12" y="26" width="20" height="38" rx="4" fill="#0e1728" stroke="#48b368" stroke-width="1.3"/>\n'
        '    <rect x="-12" y="72" width="20" height="38" rx="4" fill="#0e1728" stroke="#48b368" stroke-width="1.3"/>\n'
        '    <circle cx="224" cy="32" r="6" fill="#2fe0cf"/>\n'
        '  </g>\n'
        '\n'
        '  <!-- chip de IA -->\n'
        '  <g transform="translate(322,86)">\n'
        '    <rect x="0" y="0" width="132" height="86" rx="14" fill="#0d1424" '
        'stroke="url(#hg)" stroke-width="2"/>\n'
        '    <rect x="20" y="20" width="92" height="46" rx="6" fill="#16223a" stroke="#7c6cff" stroke-width="1.2"/>\n'
        '    <text x="66" y="48" font-family="monospace" font-size="15" fill="#2fe0cf" '
        'text-anchor="middle">NPU</text>\n'
        '    <g stroke="#7c6cff" stroke-width="2" stroke-linecap="round" opacity=".8">\n'
        '      <path d="M14 0v-12M40 0v-12M66 0v-12M92 0v-12M118 0v-12"/>\n'
        '      <path d="M14 86v12M40 86v12M66 86v12M92 86v12M118 86v12"/>\n'
        '    </g>\n'
        '  </g>\n'
        '\n'
        '  <!-- firewall -->\n'
        '  <g transform="translate(330,232)">\n'
        '    <rect x="0" y="0" width="164" height="104" rx="16" fill="#1b2436" stroke="#7c6cff" stroke-width="2"/>\n'
        '    <g fill="#0b1220" stroke="#98a3b5" stroke-width="1.3">\n'
        '      <rect x="16" y="30" width="30" height="22" rx="3"/>\n'
        '      <rect x="54" y="30" width="30" height="22" rx="3"/>\n'
        '      <rect x="92" y="30" width="30" height="22" rx="3"/>\n'
        '      <rect x="130" y="30" width="30" height="22" rx="3"/>\n'
        '    </g>\n'
        '    <g fill="#2fe0cf">\n'
        '      <circle cx="20" cy="16" r="4"/><circle cx="36" cy="16" r="4" opacity=".6"/>\n'
        '      <circle cx="52" cy="16" r="4" opacity=".35"/>\n'
        '    </g>\n'
        '    <text x="82" y="86" font-family="monospace" font-size="12" fill="#c3ccdb" '
        'text-anchor="middle" opacity=".75">pfSense</text>\n'
        '  </g>\n'
        '\n'
        '  <!-- nodos de red -->\n'
        '  <g stroke="#2fe0cf" stroke-width="1.6" opacity=".55">\n'
        '    <path d="M120 130 L322 130" stroke-dasharray="4 7"/>\n'
        '    <path d="M250 300 L330 300" stroke-dasharray="4 7"/>\n'
        '  </g>\n'
        '  <g fill="#ff8a4c">\n'
        '    <circle cx="212" cy="130" r="6"/>\n'
        '    <circle cx="288" cy="300" r="5" opacity=".8"/>\n'
        '    <circle cx="104" cy="368" r="5" opacity=".65"/>\n'
        '  </g>\n'
        '</svg>\n'
    )


def chatbot() -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 460" role="img" fill="none">\n'
        '  <defs>\n'
        '    <linearGradient id="cg" x1="0" y1="0" x2="1" y2="1">\n'
        '      <stop offset="0%" stop-color="#2fe0cf"/>\n'
        '      <stop offset="55%" stop-color="#7c6cff"/>\n'
        '      <stop offset="100%" stop-color="#ff8a4c"/>\n'
        '    </linearGradient>\n'
        '    <radialGradient id="chalo" cx="50%" cy="50%" r="50%">\n'
        '      <stop offset="0%" stop-color="#7c6cff" stop-opacity=".3"/>\n'
        '      <stop offset="100%" stop-color="#7c6cff" stop-opacity="0"/>\n'
        '    </radialGradient>\n'
        '  </defs>\n'
        '  <circle cx="260" cy="230" r="210" fill="url(#chalo)"/>\n'
        '\n'
        '  <!-- ventana de chat -->\n'
        '  <rect x="64" y="52" width="300" height="252" rx="22" fill="#0f1728" '
        'stroke="#25324a" stroke-width="2"/>\n'
        '  <rect x="64" y="52" width="300" height="46" rx="22" fill="#151f33"/>\n'
        '  <rect x="64" y="82" width="300" height="16" fill="#151f33"/>\n'
        '  <circle cx="90" cy="75" r="6" fill="#ff5c8a"/>\n'
        '  <circle cx="110" cy="75" r="6" fill="#ff8a4c"/>\n'
        '  <circle cx="130" cy="75" r="6" fill="#2fe0cf"/>\n'
        '\n'
        '  <g>\n'
        '    <rect x="88" y="122" width="188" height="52" rx="14" fill="#1b2740"/>\n'
        '    <rect x="104" y="140" width="120" height="7" rx="3.5" fill="#4d5f80"/>\n'
        '    <rect x="104" y="155" width="88" height="7" rx="3.5" fill="#3b4a66"/>\n'
        '  </g>\n'
        '  <g>\n'
        '    <rect x="150" y="190" width="192" height="52" rx="14" fill="url(#cg)" opacity=".9"/>\n'
        '    <rect x="168" y="208" width="140" height="7" rx="3.5" fill="#0b1220" opacity=".55"/>\n'
        '    <rect x="168" y="223" width="96" height="7" rx="3.5" fill="#0b1220" opacity=".4"/>\n'
        '  </g>\n'
        '  <g>\n'
        '    <rect x="88" y="258" width="150" height="26" rx="13" fill="#1b2740"/>\n'
        '    <circle cx="106" cy="271" r="4" fill="#2fe0cf"/>\n'
        '    <circle cx="120" cy="271" r="4" fill="#2fe0cf" opacity=".6"/>\n'
        '    <circle cx="134" cy="271" r="4" fill="#2fe0cf" opacity=".35"/>\n'
        '  </g>\n'
        '\n'
        '  <!-- red neuronal -->\n'
        '  <g stroke="#7c6cff" stroke-width="1.5" opacity=".65">\n'
        '    <path d="M400 120 L448 96 M400 120 L448 168 M400 190 L448 168 M400 190 L448 242 '
        'M448 168 L452 96 M448 168 L452 242"/>\n'
        '  </g>\n'
        '  <g fill="#0f1728" stroke="url(#cg)" stroke-width="2">\n'
        '    <circle cx="400" cy="120" r="13"/><circle cx="400" cy="190" r="13"/>\n'
        '    <circle cx="448" cy="96" r="11"/><circle cx="448" cy="168" r="13"/>\n'
        '    <circle cx="448" cy="242" r="11"/><circle cx="452" cy="96" r="9"/>\n'
        '  </g>\n'
        '  <g fill="#2fe0cf">\n'
        '    <circle cx="396" cy="116" r="3"/><circle cx="404" cy="124" r="3" opacity=".7"/>\n'
        '  </g>\n'
        '\n'
        '  <!-- base de conocimiento -->\n'
        '  <g transform="translate(372,290)">\n'
        '    <rect x="0" y="0" width="112" height="92" rx="14" fill="#0f1728" stroke="#25324a" stroke-width="2"/>\n'
        '    <g fill="#2fe0cf" opacity=".85">\n'
        '      <rect x="16" y="22" width="80" height="8" rx="4"/>\n'
        '      <rect x="16" y="42" width="60" height="8" rx="4" opacity=".7"/>\n'
        '      <rect x="16" y="62" width="72" height="8" rx="4" opacity=".5"/>\n'
        '    </g>\n'
        '  </g>\n'
        '\n'
        '  <!-- chip local -->\n'
        '  <g transform="translate(96,330)">\n'
        '    <rect x="0" y="0" width="118" height="74" rx="14" fill="#0f1728" '
        'stroke="url(#cg)" stroke-width="2"/>\n'
        '    <text x="59" y="34" font-family="monospace" font-size="14" fill="#2fe0cf" '
        'text-anchor="middle">LLM</text>\n'
        '    <text x="59" y="54" font-family="monospace" font-size="9" fill="#8fa1c0" '
        'text-anchor="middle" opacity=".8">local · 8GB</text>\n'
        '  </g>\n'
        '</svg>\n'
    )


def vacio() -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 160" role="img" fill="none">\n'
        '  <defs>\n'
        '    <linearGradient id="vg" x1="0" y1="0" x2="1" y2="1">\n'
        '      <stop offset="0%" stop-color="#2fe0cf"/>\n'
        '      <stop offset="100%" stop-color="#7c6cff"/>\n'
        '    </linearGradient>\n'
        '  </defs>\n'
        '  <rect x="40" y="52" width="140" height="86" rx="12" stroke="url(#vg)" '
        'stroke-width="2.4" fill="#0f1728" opacity=".85"/>\n'
        '  <path d="M40 78 L96 44 L154 78" stroke="url(#vg)" stroke-width="2.4" '
        'fill="none" stroke-linejoin="round"/>\n'
        '  <path d="M72 104 h76" stroke="#4d5f80" stroke-width="5" stroke-linecap="round"/>\n'
        '  <path d="M72 120 h44" stroke="#4d5f80" stroke-width="5" stroke-linecap="round" opacity=".6"/>\n'
        '  <circle cx="164" cy="44" r="16" fill="none" stroke="#ff8a4c" stroke-width="3"/>\n'
        '  <path d="M175 55 l14 14" stroke="#ff8a4c" stroke-width="4" stroke-linecap="round"/>\n'
        '</svg>\n'
    )


# --------------------------------------------------------------------------
def main() -> None:
    PROD.mkdir(parents=True, exist_ok=True)

    productos = {
        "sbc-board": sbc_board,
        "orange-pi": orange_pi,
        "mini-pc": mini_pc,
        "router": router,
        "rack": rack,
        "ai-module": ai_module,
        "jetson": jetson,
        "psu": psu,
        "cooling": cooling,
        "storage": storage,
        "switch": switch,
        "consulting": consulting,
        "seguridad": seguridad,
    }

    for nombre, generador in productos.items():
        (PROD / f"{nombre}.svg").write_text(generador(), encoding="utf-8")

    # Iconos de línea de negocio (reutilizan la ilustración del producto).
    (IMG / "sbc-board.svg").write_text(sbc_board(), encoding="utf-8")
    (IMG / "router.svg").write_text(router(), encoding="utf-8")
    (IMG / "ai-module.svg").write_text(ai_module(), encoding="utf-8")
    (IMG / "consulting.svg").write_text(consulting(), encoding="utf-8")
    (IMG / "accesorios.svg").write_text(accesorios(), encoding="utf-8")
    (IMG / "seguridad.svg").write_text(seguridad(), encoding="utf-8")

    (IMG / "logo.svg").write_text(logo(), encoding="utf-8")
    (IMG / "hero.svg").write_text(hero(), encoding="utf-8")
    (IMG / "chatbot.svg").write_text(chatbot(), encoding="utf-8")
    (IMG / "vacio.svg").write_text(vacio(), encoding="utf-8")

    total = len(list(PROD.glob("*.svg"))) + len(list(IMG.glob("*.svg")))
    print(f"Listo: {total} ilustraciones SVG en {IMG}")


if __name__ == "__main__":
    main()
