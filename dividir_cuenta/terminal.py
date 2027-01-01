"""Interfaz de terminal para dividir una cuenta."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from .calculos import (
    PORCENTAJE_PROPINA_PREDETERMINADO,
    calcular_propina_porcentaje,
    dividir_cuenta,
    formatear_pesos,
    parsear_monto,
)


class _FormateadorAyuda(argparse.HelpFormatter):
    """Presenta los títulos de argparse en español."""

    def _format_usage(self, usage, actions, groups, prefix=None):
        return super()._format_usage(usage, actions, groups, "Uso: ")

    def start_section(self, heading: str) -> None:
        titulos = {
            "positional arguments": "argumentos posicionales",
            "optional arguments": "opciones",
            "options": "opciones",
        }
        super().start_section(titulos.get(heading, heading))


class _AnalizadorArgumentos(argparse.ArgumentParser):
    """Traduce a español los errores generados al parsear la CLI."""

    def error(self, mensaje: str) -> None:
        print(
            f"Uso: {self.prog} [opciones] <monto> <persona> [persona ...]",
            file=sys.stderr,
        )
        if "not allowed with argument" in mensaje:
            texto = (
                "use solo una de las opciones --propina-porcentaje "
                "o --propina-monto."
            )
        elif "invalid int value" in mensaje:
            texto = "el porcentaje de propina debe ser un número entero."
        elif "expected one argument" in mensaje:
            texto = "falta el valor requerido para una opción."
        elif mensaje.startswith("unrecognized arguments:"):
            texto = f"argumentos no reconocidos: {mensaje.split(':', 1)[1].strip()}."
        elif mensaje.startswith("the following arguments are required:"):
            texto = "indique el monto y al menos una persona."
        else:
            texto = "argumentos inválidos; revise el uso mostrado arriba."
        print(f"Error: {texto}", file=sys.stderr)
        raise SystemExit(2)


def _crear_analizador_argumentos() -> argparse.ArgumentParser:
    analizador = _AnalizadorArgumentos(
        prog="python -m dividir_cuenta",
        description="Divide una cuenta en pesos colombianos entre varias personas.",
        add_help=False,
        formatter_class=_FormateadorAyuda,
    )
    analizador.add_argument(
        "-h",
        "--help",
        action="help",
        help="muestra este mensaje de ayuda y termina.",
    )
    tipo_propina = analizador.add_mutually_exclusive_group()
    tipo_propina.add_argument(
        "--propina-porcentaje",
        type=int,
        metavar="PORCENTAJE",
        help="porcentaje de propina (1 a 100; si se omite, se propone 10 por ciento)",
    )
    tipo_propina.add_argument(
        "--propina-monto",
        metavar="MONTO",
        help="monto fijo de propina para toda la cuenta, en COP",
    )
    analizador.add_argument("monto", help="monto base de la cuenta, en COP")
    analizador.add_argument(
        "personas", nargs="+", help="personas que dividen la cuenta"
    )
    return analizador


def _preguntar_si_incluir_propina(descripcion: str) -> bool | None:
    while True:
        try:
            respuesta = input(
                f"¿Desea incluir {descripcion}? (s/n): "
            ).strip().casefold()
        except EOFError:
            return None
        if respuesta in {"s", "si", "sí"}:
            return True
        if respuesta in {"n", "no"}:
            return False
        print("Respuesta inválida. Escriba s o n.", file=sys.stderr)


def ejecutar(argumentos_cli: Sequence[str] | None = None) -> int:
    """Procesa el monto y los nombres recibidos desde la terminal."""
    argumentos = list(sys.argv[1:] if argumentos_cli is None else argumentos_cli)
    analizador = _crear_analizador_argumentos()
    try:
        opciones = analizador.parse_args(argumentos)
    except SystemExit as error:
        return int(error.code)

    try:
        total_centavos = parsear_monto(opciones.monto)
    except ValueError as error:
        print(f"Error: monto inválido: {error}.", file=sys.stderr)
        return 2

    if total_centavos <= 0:
        print("Error: el monto debe ser mayor que cero.", file=sys.stderr)
        return 2

    personas = [nombre.strip() for nombre in opciones.personas]
    try:
        # Validar las personas antes de solicitar una decisión interactiva.
        dividir_cuenta(0, personas)
    except ValueError as error:
        print(f"Error: {error}.", file=sys.stderr)
        return 2

    try:
        if opciones.propina_porcentaje is not None:
            calcular_propina_porcentaje(total_centavos, opciones.propina_porcentaje)
            descripcion_propina = f"una propina del {opciones.propina_porcentaje}%"
            propina_fija_centavos = None
        elif opciones.propina_monto is not None:
            propina_fija_centavos = parsear_monto(opciones.propina_monto)
            if propina_fija_centavos <= 0:
                raise ValueError("el monto de propina debe ser mayor que cero")
            descripcion_propina = (
                f"una propina de {formatear_pesos(propina_fija_centavos)}"
            )
        else:
            propina_fija_centavos = None
            descripcion_propina = (
                f"una propina del {PORCENTAJE_PROPINA_PREDETERMINADO}%"
            )
    except ValueError as error:
        print(f"Error: propina inválida: {error}.", file=sys.stderr)
        return 2

    incluir_propina = _preguntar_si_incluir_propina(descripcion_propina)
    if incluir_propina is None:
        print(
            "Error: se requiere responder si desea incluir propina (s/n).",
            file=sys.stderr,
        )
        return 2
    propina_centavos = 0
    if incluir_propina:
        if propina_fija_centavos is not None:
            propina_centavos = propina_fija_centavos
        else:
            porcentaje = (
                opciones.propina_porcentaje
                if opciones.propina_porcentaje is not None
                else PORCENTAJE_PROPINA_PREDETERMINADO
            )
            propina_centavos = calcular_propina_porcentaje(total_centavos, porcentaje)

    total_a_distribuir = total_centavos + propina_centavos
    pagos = dividir_cuenta(total_a_distribuir, personas)

    if incluir_propina:
        print(f"Base de la cuenta: {formatear_pesos(total_centavos)}")
        print(f"Propina: {formatear_pesos(propina_centavos)}")
        print(f"Total a distribuir: {formatear_pesos(total_a_distribuir)}")

    for persona, monto_centavos in pagos.items():
        print(f"{persona}: {formatear_pesos(monto_centavos)}")
    total_distribuido = sum(pagos.values())
    print(f"Total distribuido: {formatear_pesos(total_distribuido)}")
    return 0
