"""Pruebas unitarias para dividir cuentas en COP."""

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout

from split_bill.cli import main
from split_bill.core import format_pesos, parse_amount, split


class PruebasMontos(unittest.TestCase):
    def test_parsea_pesos_enteros_y_agrupados(self) -> None:
        self.assertEqual(parse_amount("12500"), 1_250_000)
        self.assertEqual(parse_amount("12.500"), 1_250_000)
        self.assertEqual(parse_amount("1.234.567"), 123_456_700)

    def test_parsea_centavos(self) -> None:
        self.assertEqual(parse_amount("12500.50"), 1_250_050)
        self.assertEqual(parse_amount("12500.5"), 1_250_050)
        self.assertEqual(parse_amount("12.500,05"), 1_250_005)

    def test_rechaza_montos_invalidos(self) -> None:
        for texto in ("", "abc", "-10", "12.500.50", "12.3456", "1,234"):
            with self.subTest(texto=texto), self.assertRaises(ValueError):
                parse_amount(texto)

    def test_formatea_pesos_y_centavos(self) -> None:
        self.assertEqual(format_pesos(1_250_000), "$12.500 COP")
        self.assertEqual(format_pesos(1_250_050), "$12.500,50 COP")
        self.assertEqual(format_pesos(1_250_001), "$12.500,01 COP")
        self.assertEqual(format_pesos(0), "$0 COP")


class PruebasDivision(unittest.TestCase):
    def test_divide_por_partes_iguales(self) -> None:
        self.assertEqual(
            split(60000 * 100, ["Ana", "Luis", "Marta"]),
            {"Ana": 2_000_000, "Luis": 2_000_000, "Marta": 2_000_000},
        )

    def test_reparte_pesos_sobrantes_en_orden(self) -> None:
        pagos = split(100000 * 100, ["Ana", "Luis", "Marta"])
        self.assertEqual(
            pagos,
            {"Ana": 3_333_400, "Luis": 3_333_300, "Marta": 3_333_300},
        )
        self.assertEqual(sum(pagos.values()), 100000 * 100)

    def test_reparte_centavos_sobrantes_sin_perdidas(self) -> None:
        pagos = split(100 * 100 + 1, ["Ana", "Luis", "Marta"])
        self.assertEqual(list(pagos.values()), [3334, 3334, 3333])
        self.assertEqual(sum(pagos.values()), 100 * 100 + 1)

    def test_rechaza_total_y_personas_invalidos(self) -> None:
        casos = (
            (-1, ["Ana"]),
            (100, []),
            (100, [""]),
            (100, ["Ana", "Ana"]),
        )
        for total, personas in casos:
            with self.subTest(total=total, personas=personas), self.assertRaises(ValueError):
                split(total, personas)


class PruebasTerminal(unittest.TestCase):
    def test_muestra_distribucion_y_total(self) -> None:
        salida = io.StringIO()
        with redirect_stdout(salida):
            codigo = main(["100000", "Ana", "Luis", "Marta"])
        self.assertEqual(codigo, 0)
        self.assertEqual(
            salida.getvalue(),
            "Ana: $33.334 COP\n"
            "Luis: $33.333 COP\n"
            "Marta: $33.333 COP\n"
            "Total distribuido: $100.000 COP\n",
        )

    def test_informa_errores_de_entrada(self) -> None:
        for argumentos in ([], ["100"], ["cien", "Ana"], ["0", "Ana"]):
            error = io.StringIO()
            with self.subTest(argumentos=argumentos), redirect_stderr(error):
                codigo = main(argumentos)
            self.assertEqual(codigo, 2)
            self.assertTrue(error.getvalue().startswith("Error:") or "Error:" in error.getvalue())


if __name__ == "__main__":
    unittest.main()
