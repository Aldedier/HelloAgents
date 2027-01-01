"""Interfaz de terminal para dividir una cuenta."""

from __future__ import annotations

import sys
from collections.abc import Sequence

from .calculos import dividir_cuenta, formatear_pesos, parsear_monto


def ejecutar(argumentos_cli: Sequence[str] | None = None) -> int:
    """Procesa el monto y los nombres recibidos desde la terminal."""
    argumentos = list(sys.argv[1:] if argumentos_cli is None else argumentos_cli)
    if len(argumentos) < 2:
        print(
            "Uso: python -m dividir_cuenta <monto> <persona> [persona ...]",
            file=sys.stderr,
        )
        print("Error: indique el monto y al menos una persona.", file=sys.stderr)
        return 2

    try:
        total_centavos = parsear_monto(argumentos[0])
    except ValueError as error:
        print(f"Error: monto inválido: {error}.", file=sys.stderr)
        return 2

    if total_centavos <= 0:
        print("Error: el monto debe ser mayor que cero.", file=sys.stderr)
        return 2

    personas = [nombre.strip() for nombre in argumentos[1:]]
    try:
        pagos = dividir_cuenta(total_centavos, personas)
    except ValueError as error:
        print(f"Error: {error}.", file=sys.stderr)
        return 2

    for persona, monto_centavos in pagos.items():
        print(f"{persona}: {formatear_pesos(monto_centavos)}")
    total_distribuido = sum(pagos.values())
    print(f"Total distribuido: {formatear_pesos(total_distribuido)}")
    return 0
