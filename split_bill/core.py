"""Funciones de cálculo y presentación para dividir una cuenta.

Los montos se representan como enteros de centavos. Para montos expresados
sin fracción, los sobrantes se asignan en pesos enteros, como es habitual al
dividir una cuenta en COP. Si el monto incluye centavos, estos también se
reparten de forma exacta.
"""

from __future__ import annotations

import re
from collections.abc import Iterable


_MONTO_ENTERO = re.compile(r"[0-9]+\Z")
_MONTO_AGRUPADO = re.compile(r"[0-9]{1,3}(?:\.[0-9]{3})+\Z")
_MONTO_DECIMAL_PUNTO = re.compile(r"[0-9]+\.([0-9]{1,2})\Z")
_MONTO_DECIMAL_COMA = re.compile(r"([0-9]+(?:\.[0-9]{3})*),([0-9]{1,2})\Z")


def parse_amount(text: str) -> int:
    """Convierte un monto en texto a centavos enteros.

    Acepta pesos enteros (``12500`` o ``12.500``) y hasta dos decimales
    (``12500.50`` o ``12.500,50``). El punto agrupa miles cuando aparece
    seguido de grupos de tres cifras; en los demás casos puede indicar
    centavos.

    Raises:
        ValueError: Si el texto está vacío, mal formado o tiene más de dos
            cifras decimales.
    """
    if not isinstance(text, str):
        raise ValueError("el monto debe ser texto")

    texto = text.strip()
    if not texto:
        raise ValueError("el monto no puede estar vacío")

    if _MONTO_ENTERO.fullmatch(texto):
        return int(texto) * 100

    if _MONTO_AGRUPADO.fullmatch(texto):
        return int(texto.replace(".", "")) * 100

    decimal_coma = _MONTO_DECIMAL_COMA.fullmatch(texto)
    if decimal_coma:
        pesos = int(decimal_coma.group(1).replace(".", ""))
        centavos = int(decimal_coma.group(2).ljust(2, "0"))
        return pesos * 100 + centavos

    decimal_punto = _MONTO_DECIMAL_PUNTO.fullmatch(texto)
    if decimal_punto:
        pesos_texto = texto.rsplit(".", 1)[0]
        centavos = int(decimal_punto.group(1).ljust(2, "0"))
        return int(pesos_texto) * 100 + centavos

    raise ValueError(
        "use pesos enteros o hasta dos decimales, por ejemplo 12500, "
        "12.500 o 12500.50"
    )


def split(total: int, people: Iterable[str]) -> dict[str, int]:
    """Divide ``total`` centavos entre personas y devuelve sus pagos.

    Los nombres deben ser únicos para que el diccionario represente a cada
    persona y conserve el orden de entrada. Para montos enteros en pesos,
    primero se reparten los pesos y el sobrante va a las primeras personas.
    Si el total incluye centavos, se divide directamente en centavos.

    Raises:
        ValueError: Si el total no es un entero no negativo, no hay personas,
            hay nombres vacíos o se repite un nombre.
    """
    if isinstance(total, bool) or not isinstance(total, int):
        raise ValueError("el total debe ser un entero de centavos")
    if total < 0:
        raise ValueError("el total no puede ser negativo")

    try:
        nombres = list(people)
    except TypeError as error:
        raise ValueError("las personas deben ser una colección de nombres") from error

    if not nombres:
        raise ValueError("debe indicar al menos una persona")
    if any(not isinstance(nombre, str) or not nombre.strip() for nombre in nombres):
        raise ValueError("los nombres de las personas no pueden estar vacíos")
    if len(set(nombres)) != len(nombres):
        raise ValueError("cada persona debe tener un nombre único")

    cantidad = len(nombres)
    if total % 100 == 0:
        pesos_base, pesos_sobrantes = divmod(total // 100, cantidad)
        pagos = [
            (pesos_base + (indice < pesos_sobrantes)) * 100
            for indice in range(cantidad)
        ]
    else:
        centavos_base, centavos_sobrantes = divmod(total, cantidad)
        pagos = [
            centavos_base + (indice < centavos_sobrantes)
            for indice in range(cantidad)
        ]

    return dict(zip(nombres, pagos, strict=True))


def format_pesos(amount: int) -> str:
    """Formatea centavos enteros como moneda COP con separadores colombianos."""
    if isinstance(amount, bool) or not isinstance(amount, int):
        raise ValueError("el monto debe ser un entero de centavos")
    if amount < 0:
        raise ValueError("el monto no puede ser negativo")

    pesos, centavos = divmod(amount, 100)
    pesos_formateados = f"{pesos:,}".replace(",", ".")
    if centavos:
        return f"${pesos_formateados},{centavos:02d} COP"
    return f"${pesos_formateados} COP"
