"""Mini ensamblador 6502 para el homebrew de NES de ARMTech.

El ensamblador de ``py65`` sólo sabe codificar una instrucción por llamada,
así que este módulo le pone delante un frontend de dos pasadas con:

- etiquetas (``nombre:``), símbolos (``nombre = $1234``) y ``.define``;
- directivas ``.org``, ``.byte``, ``.word``, ``.text`` y ``.res``;
- expresiones aritméticas (``BASE_LETRAS + ('A' - 'A')``);
- la directiva ``.text``, que convierte una cadena ASCII en los índices de
  tile del CHR usando :mod:`scripts.nes.tiles`.

Uso típico::

    from mini_asm import Ensamblador

    ens = Ensamblador(origen=0x8000)
    ens.cargar_codigo(fuente)
    rom = ens.ensamblar()      # bytes con el PRG completo
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from py65.assembler import Assembler
from py65.devices.mpu6502 import MPU

try:  # pragma: no cover - importa como paquete o como script suelto
    from .tiles import indice_de
except ImportError:  # pragma: no cover
    from tiles import indice_de

_HEX = re.compile(r"\$([0-9A-Fa-f]+)")
_CARACTER = re.compile(r"'(\\.|[^'])'")
_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# Un identificador nunca aparece justo detrás de "$" (ahí va un literal hex)
_IDENT_OPERANDO = re.compile(r"(?<![\$\w])[A-Za-z_][A-Za-z0-9_]*")
_NUMERO = re.compile(r"(?<![\w$.\x00])[0-9]+(?![\w.\x00])")


class ErrorEnsamblado(Exception):
    """Error de sintaxis o de símbolos no definidos."""


def _evaluar(expresion: str, simbolos: dict[str, int]) -> int:
    """Evalúa una expresión aritmética con símbolos, hex y literales.

    Convención 6502: los números sin ``$`` se leen en hexadecimal (``#12`` es
    $12). Cada valor sustituido se protege con marcadores para que no vuelva
    a ser interpretado por las siguientes sustituciones.
    """
    texto = expresion.strip()
    if not texto:
        raise ErrorEnsamblado("expresión vacía")

    valores: list[int] = []

    def marcar(valor: int) -> str:
        valores.append(valor)
        return f"\x00{len(valores) - 1}\x00"

    def remplazar_hex(m: re.Match) -> str:
        return marcar(int(m.group(1), 16))

    def remplazar_car(m: re.Match) -> str:
        cuerpo = m.group(1)
        if cuerpo.startswith("\\"):
            return marcar(ord({"n": "\n", "t": "\t", "r": "\r"}.get(cuerpo[1], cuerpo[1])))
        return marcar(ord(cuerpo))

    def remplazar_num(m: re.Match) -> str:
        return marcar(int(m.group(0), 16))

    def remplazar_ident(m: re.Match) -> str:
        nombre = m.group(0)
        if nombre not in simbolos:
            raise ErrorEnsamblado(f"símbolo no definido: {nombre}")
        return marcar(simbolos[nombre])

    texto = _HEX.sub(remplazar_hex, texto)
    texto = _CARACTER.sub(remplazar_car, texto)
    texto = _IDENT.sub(remplazar_ident, texto)
    texto = _NUMERO.sub(remplazar_num, texto)

    def restaurar(m: re.Match) -> str:
        return str(valores[int(m.group(1))])

    texto = re.sub(r"\x00(\d+)\x00", restaurar, texto)

    if not re.fullmatch(r"[0-9A-Za-z_+\-*/%() \t]+", texto):
        raise ErrorEnsamblado(f"expresión no válida: {expresion}")
    try:
        return int(eval(texto, {"__builtins__": {}}, {}))
    except Exception as exc:  # noqa: BLE001 - queremos el mensaje original
        raise ErrorEnsamblado(f"expresión no válida: {expresion} ({exc})") from exc


class _Item:
    """Una línea ya clasificada."""

    __slots__ = ("tipo", "texto", "simbolo", "operador", "operando", "linea")

    def __init__(self, tipo, texto, simbolo=None, operador=None, operando=None, linea=0):
        self.tipo = tipo  # 'etiqueta' | 'define' | 'org' | 'instruccion' | 'datos'
        self.texto = texto
        self.simbolo = simbolo
        self.operador = operador  # '.byte' | '.word' | '.text' | '.res'
        self.operando = operando
        self.linea = linea


class Ensamblador:
    """Ensamblador 6502 de dos pasadas con etiquetas y directivas."""

    def __init__(self, origen: int = 0x8000):
        self.origen = origen
        self._asm = Assembler(MPU())
        self._items: list[_Item] = []
        self._simbolos: dict[str, int] = {}
        self._etiquetas: set[str] = set()
        self._estricto = False

    # ---------- carga ----------
    def cargar_codigo(self, fuente: str) -> None:
        self._items = self._parse(fuente.splitlines())
        self._simbolos = {}
        self._etiquetas = set()

    def cargar_archivo(self, ruta: str | Path) -> None:
        self.cargar_codigo(Path(ruta).read_text(encoding="utf-8"))

    def _parse(self, lineas: list[str]) -> list[_Item]:
        items: list[_Item] = []
        for numero, cruda in enumerate(lineas, start=1):
            linea = self._quitar_comentario(cruda).strip()
            if not linea:
                continue
            # etiqueta al inicio (sola o seguida de instrucción)
            if linea.endswith(":") and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*:", linea):
                items.append(_Item("etiqueta", linea[:-1], simbolo=linea[:-1], linea=numero))
                continue
            etiqueta_con_instruccion = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.+)$", linea)
            if etiqueta_con_instruccion:
                nombre = etiqueta_con_instruccion.group(1)
                resto = etiqueta_con_instruccion.group(2).strip()
                items.append(_Item("etiqueta", nombre, simbolo=nombre, linea=numero))
                linea = resto
                if not linea:
                    continue
            if re.match(r"^[A-Za-z_][A-Za-z0-9_]*\s*=", linea):
                nombre, expr = linea.split("=", 1)
                items.append(_Item("define", linea, simbolo=nombre.strip(), operando=expr.strip(), linea=numero))
                continue
            if linea.startswith("."):
                partes = linea.split(None, 1)
                directiva = partes[0].lower()
                argumento = partes[1].strip() if len(partes) > 1 else ""
                if directiva == ".org":
                    items.append(_Item("org", linea, operando=argumento, linea=numero))
                elif directiva == ".define":
                    nombre, _, expr = argumento.partition("=")
                    if not expr:
                        partes_define = argumento.split(None, 1)
                        nombre = partes_define[0]
                        expr = partes_define[1] if len(partes_define) > 1 else ""
                    items.append(
                        _Item("define", linea, simbolo=nombre.strip(), operando=expr.strip(), linea=numero)
                    )
                elif directiva in (".byte", ".word", ".text", ".res"):
                    items.append(_Item("datos", linea, operador=directiva, operando=argumento, linea=numero))
                else:
                    raise ErrorEnsamblado(f"directiva desconocida en la línea {numero}: {linea}")
                continue
            # instrucción (posiblemente con etiqueta delante: "etiq nop")
            partes = linea.split(None, 1)
            mnemonico = partes[0].lower()
            operando = partes[1].strip() if len(partes) > 1 else ""
            items.append(_Item("instruccion", linea, operador=mnemonico, operando=operando, linea=numero))
        return items

    @staticmethod
    def _quitar_comentario(linea: str) -> str:
        en_cadena = False
        for indice, caracter in enumerate(linea):
            if caracter == '"':
                en_cadena = not en_cadena
            elif caracter == ";" and not en_cadena:
                return linea[:indice]
        return linea

    # ---------- símbolos ----------
    def _resolver_operando(self, operando: str) -> str:
        """Sustituye símbolos por su valor con el formato que espera py65."""
        if not operando:
            return operando

        # Operadores de byte bajo/alto: "#<etiqueta" y "#>etiqueta".
        if operando.startswith("#<") or operando.startswith("#>"):
            expresion = operando[2:].strip()
            try:
                valor = _evaluar(expresion, self._simbolos)
            except ErrorEnsamblado:
                if self._estricto:
                    raise
                valor = 0x8000
            if operando.startswith("#>"):
                valor = (valor >> 8) & 0xFF
            return f"#${valor & 0xFF:02X}"

        inmediato = operando.startswith("#")
        cuerpo = operando[1:] if inmediato else operando
        if inmediato:
            cuerpo = "#" + cuerpo

        def formato(valor: int) -> str:
            if inmediato:
                return f"${valor:02X}"
            if valor <= 0xFF:
                return f"${valor:02X}"
            return f"${valor:04X}"

        def remplazar(m: re.Match) -> str:
            nombre = m.group(0)
            if nombre.lower() in ("x", "y", "a"):
                return nombre
            if nombre not in self._simbolos:
                if self._estricto:
                    raise ErrorEnsamblado(f"símbolo no definido: {nombre}")
                # En la fase de cálculo de direcciones las etiquetas aún no
                # existen: se usa un valor auxiliar (siempre de 4 dígitos, así
                # el tamaño de la instrucción no cambia).
                return "$8000"
            return formato(self._simbolos[nombre])

        # No tocar dentro de paréntesis de direccionamiento indirecto: los
        # símbolos también se sustituyen allí, pero el formato es el mismo.
        return _IDENT_OPERANDO.sub(remplazar, cuerpo)

    def _tamano_instruccion(self, item: _Item) -> int:
        instruccion = item.operador
        operando = self._resolver_operando(item.operando)
        sentencia = f"{instruccion.upper()} {operando}".strip()
        try:
            return len(self._asm.assemble(sentencia, self._pc_actual))
        except Exception as exc:  # noqa: BLE001
            raise ErrorEnsamblado(f"línea {item.linea}: no se pudo ensamblar «{sentencia}» ({exc})") from exc

    # ---------- pasadas ----------
    def _pasar_etiquetas(self) -> None:
        """Calcula direcciones de etiquetas iterando hasta el punto fijo."""
        # 1) Los símbolos (.define) no dependen de las etiquetas: se resuelven
        #    primero y en orden de aparición.
        simbolos: dict[str, int] = {}
        for item in self._items:
            if item.tipo == "define":
                simbolos[item.simbolo] = _evaluar(item.operando, simbolos)

        # 2) Las direcciones de código se iteran hasta que se estabilizan.
        etiquetas: dict[str, int] = {}
        for _ in range(16):
            self._simbolos = {**simbolos, **etiquetas}
            self._etiquetas = set(etiquetas)
            pc = self.origen
            nuevas: dict[str, int] = {}
            for item in self._items:
                if item.tipo in ("define", "etiqueta"):
                    if item.tipo == "etiqueta":
                        nuevas[item.simbolo] = pc
                    continue
                if item.tipo == "org":
                    pc = _evaluar(item.operando, self._simbolos)
                    continue
                self._pc_actual = pc
                if item.tipo == "instruccion":
                    pc += self._tamano_instruccion(item)
                else:
                    pc += self._tamano_datos(item, self._simbolos)
            if nuevas == etiquetas:
                break
            etiquetas = nuevas

        self._simbolos = {**simbolos, **etiquetas}
        self._etiquetas = set(etiquetas)

    def _tamano_datos(self, item: _Item, contexto: dict[str, int]) -> int:
        if item.operador == ".res":
            return _evaluar(item.operando, contexto)
        if item.operador == ".text":
            return len(self._texto(item)) + 1
        if item.operador == ".byte":
            return len(self._lista(item.operando))
        if item.operador == ".word":
            return 2 * len(self._lista(item.operando))
        raise ErrorEnsamblado(f"directiva no soportada: {item.operador}")

    @staticmethod
    def _lista(operando: str) -> list[str]:
        return [parte.strip() for parte in operando.split(",") if parte.strip()]

    def _texto(self, item: _Item) -> bytes:
        crudo = item.operando.strip()
        if not (crudo.startswith('"') and crudo.endswith('"')):
            raise ErrorEnsamblado(f".text espera una cadena entrecomillada (línea {item.linea})")
        return bytes(indice_de(caracter) for caracter in crudo[1:-1])

    # ---------- ensamblado ----------
    def ensamblar(self) -> bytes:
        """Devuelve los bytes del programa (PRG) con los vectores al final."""
        self._pasar_etiquetas()
        self._estricto = True
        salida = bytearray()
        pc = self.origen
        for item in self._items:
            if item.tipo in ("etiqueta", "define"):
                continue
            if item.tipo == "org":
                relleno = pc - self.origen
                if relleno < 0:
                    raise ErrorEnsamblado(".org retrocede el contador de programa")
                salida.extend(b"\xff" * relleno)
                pc = self.origen + len(salida)
                continue
            self._pc_actual = pc
            if item.tipo == "instruccion":
                sentencia = f"{item.operador.upper()} {self._resolver_operando(item.operando)}".strip()
                try:
                    bytes_ = self._asm.assemble(sentencia, pc)
                except Exception as exc:  # noqa: BLE001
                    raise ErrorEnsamblado(f"línea {item.linea}: «{sentencia}» ({exc})") from exc
                salida.extend(bytes_)
                pc += len(bytes_)
                continue
            # datos
            if item.operador == ".byte":
                for expresion in self._lista(item.operando):
                    salida.append(_evaluar(expresion, self._simbolos) & 0xFF)
            elif item.operador == ".word":
                for expresion in self._lista(item.operando):
                    valor = _evaluar(expresion, self._simbolos) & 0xFFFF
                    salida.extend([valor & 0xFF, valor >> 8])
            elif item.operador == ".text":
                salida.extend(self._texto(item))
                salida.append(0)
            elif item.operador == ".res":
                salida.extend(b"\xff" * _evaluar(item.operando, self._simbolos))
            pc = self.origen + len(salida)
        return bytes(salida)
