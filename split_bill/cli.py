"""Interfaz de terminal para dividir una cuenta."""

from __future__ import annotations

import sys
from collections.abc import Sequence

from .core import format_pesos, parse_amount, split


def main(argv: Sequence[str] | None = None) -> int:
    """Ejecuta la CLI; recibe el monto seguido de uno o más nombres."""
    argumentos = list(sys.argv[1:] if argv is None else argv)
    if len(argumentos) < 2:
        print(
            "Uso: python -m split_bill <monto> <persona> [persona ...]",
            file=sys.stderr,
        )
        print("Error: indique el monto y al menos una persona.", file=sys.stderr)
        return 2

    try:
        total = parse_amount(argumentos[0])
    except ValueError as error:
        print(f"Error: monto inválido: {error}.", file=sys.stderr)
        return 2

    if total <= 0:
        print("Error: el monto debe ser mayor que cero.", file=sys.stderr)
        return 2

    personas = [nombre.strip() for nombre in argumentos[1:]]
    try:
        pagos = split(total, personas)
    except ValueError as error:
        print(f"Error: {error}.", file=sys.stderr)
        return 2

    for persona, monto in pagos.items():
        print(f"{persona}: {format_pesos(monto)}")
    print(f"Total distribuido: {format_pesos(sum(pagos.values()))}")
    return 0
