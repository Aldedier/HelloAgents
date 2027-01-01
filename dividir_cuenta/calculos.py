"""Funciones de cálculo y presentación para dividir una cuenta en COP."""

from __future__ import annotations

import re
from collections.abc import Iterable


_MONTO_ENTERO = re.compile(r"[0-9]+\Z")
_MONTO_AGRUPADO = re.compile(r"[0-9]{1,3}(?:\.[0-9]{3})+\Z")
_MONTO_DECIMAL_PUNTO = re.compile(r"[0-9]+\.([0-9]{1,2})\Z")
_MONTO_DECIMAL_COMA = re.compile(
    r"((?:[0-9]+|[0-9]{1,3}(?:\.[0-9]{3})+)),([0-9]{1,2})\Z"
)
PORCENTAJE_PROPINA_PREDETERMINADO = 10


def parsear_monto(texto: str) -> int:
    """Convierte un monto textual a centavos enteros.

    Acepta pesos enteros (``12500`` o ``12.500``) y hasta dos decimales
    (``12500.50`` o ``12.500,50``). Los miles agrupados deben usar grupos
    de tres cifras después del primer grupo de una a tres cifras.

    Raises:
        ValueError: Si el texto está vacío, mal formado o tiene más de dos
            cifras decimales.
    """
    if not isinstance(texto, str):
        raise ValueError("el monto debe ser texto")

    texto_limpio = texto.strip()
    if not texto_limpio:
        raise ValueError("el monto no puede estar vacío")

    if _MONTO_ENTERO.fullmatch(texto_limpio):
        return int(texto_limpio) * 100

    if _MONTO_AGRUPADO.fullmatch(texto_limpio):
        return int(texto_limpio.replace(".", "")) * 100

    decimal_coma = _MONTO_DECIMAL_COMA.fullmatch(texto_limpio)
    if decimal_coma:
        pesos = int(decimal_coma.group(1).replace(".", ""))
        centavos = int(decimal_coma.group(2).ljust(2, "0"))
        return pesos * 100 + centavos

    decimal_punto = _MONTO_DECIMAL_PUNTO.fullmatch(texto_limpio)
    if decimal_punto:
        pesos_texto = texto_limpio.rsplit(".", 1)[0]
        centavos = int(decimal_punto.group(1).ljust(2, "0"))
        return int(pesos_texto) * 100 + centavos

    raise ValueError(
        "use pesos enteros o hasta dos decimales, por ejemplo 12500, "
        "12.500 o 12500.50"
    )


def dividir_cuenta(total_centavos: int, personas: Iterable[str]) -> dict[str, int]:
    """Distribuye ``total_centavos`` en partes equilibradas de un centavo.

    Los sobrantes de centavos se asignan a las primeras personas, respetando
    el orden de entrada. Los nombres deben ser únicos para que el diccionario
    represente a cada persona.

    Raises:
        ValueError: Si el total no es un entero no negativo, no hay personas,
            hay nombres vacíos o se repite un nombre.
    """
    if isinstance(total_centavos, bool) or not isinstance(total_centavos, int):
        raise ValueError("el total debe ser un entero de centavos")
    if total_centavos < 0:
        raise ValueError("el total no puede ser negativo")

    try:
        nombres = list(personas)
    except TypeError as error:
        raise ValueError("las personas deben ser una colección de nombres") from error

    if not nombres:
        raise ValueError("debe indicar al menos una persona")
    if any(not isinstance(nombre, str) or not nombre.strip() for nombre in nombres):
        raise ValueError("los nombres de las personas no pueden estar vacíos")
    if len(set(nombres)) != len(nombres):
        raise ValueError("cada persona debe tener un nombre único")

    cantidad_personas = len(nombres)
    centavos_base, centavos_sobrantes = divmod(total_centavos, cantidad_personas)
    pagos = [
        centavos_base + (indice < centavos_sobrantes)
        for indice in range(cantidad_personas)
    ]
    return dict(zip(nombres, pagos, strict=True))


def calcular_propina_porcentaje(total_centavos: int, porcentaje: int) -> int:
    """Calcula una propina porcentual en centavos, redondeada mitad arriba.

    El porcentaje debe ser un entero entre 1 y 100. La operación usa
    aritmética entera: los medios centavos se redondean hacia arriba.
    """
    if isinstance(total_centavos, bool) or not isinstance(total_centavos, int):
        raise ValueError("el total debe ser un entero de centavos")
    if total_centavos < 0:
        raise ValueError("el total no puede ser negativo")
    if isinstance(porcentaje, bool) or not isinstance(porcentaje, int):
        raise ValueError("el porcentaje de propina debe ser un número entero")
    if not 1 <= porcentaje <= 100:
        raise ValueError("el porcentaje de propina debe estar entre 1 y 100")

    return (total_centavos * porcentaje + 50) // 100


def formatear_pesos(monto_centavos: int) -> str:
    """Formatea centavos enteros como moneda COP con separadores colombianos."""
    if isinstance(monto_centavos, bool) or not isinstance(monto_centavos, int):
        raise ValueError("el monto debe ser un entero de centavos")
    if monto_centavos < 0:
        raise ValueError("el monto no puede ser negativo")

    pesos, centavos = divmod(monto_centavos, 100)
    pesos_formateados = f"{pesos:,}".replace(",", ".")
    if centavos:
        return f"${pesos_formateados},{centavos:02d} COP"
    return f"${pesos_formateados} COP"
