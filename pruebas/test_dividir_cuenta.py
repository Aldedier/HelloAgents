"""Pruebas unitarias para dividir cuentas en COP."""

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout

from dividir_cuenta.calculos import dividir_cuenta, formatear_pesos, parsear_monto
from dividir_cuenta.terminal import ejecutar


class PruebasMontos(unittest.TestCase):
    def test_parsea_pesos_enteros_y_agrupados(self) -> None:
        self.assertEqual(parsear_monto("12500"), 1_250_000)
        self.assertEqual(parsear_monto("12.500"), 1_250_000)
        self.assertEqual(parsear_monto("1.234.567"), 123_456_700)

    def test_parsea_centavos(self) -> None:
        self.assertEqual(parsear_monto("12500.50"), 1_250_050)
        self.assertEqual(parsear_monto("12500.5"), 1_250_050)
        self.assertEqual(parsear_monto("12.500,05"), 1_250_005)

    def test_rechaza_montos_invalidos(self) -> None:
        montos_invalidos = (
            "",
            "abc",
            "-10",
            "12.500.50",
            "12.3456",
            "1,234",
            "1234.567,50",
            "12.34.567,50",
        )
        for texto in montos_invalidos:
            with self.subTest(texto=texto), self.assertRaises(ValueError):
                parsear_monto(texto)

    def test_parsea_monto_grande(self) -> None:
        texto = "9" * 40
        self.assertEqual(parsear_monto(texto), int(texto) * 100)

    def test_formatea_pesos_centavos_y_millones(self) -> None:
        self.assertEqual(formatear_pesos(1_250_000), "$12.500 COP")
        self.assertEqual(formatear_pesos(1_250_050), "$12.500,50 COP")
        self.assertEqual(formatear_pesos(1_250_001), "$12.500,01 COP")
        self.assertEqual(formatear_pesos(100_000_000), "$1.000.000 COP")
        self.assertEqual(formatear_pesos(0), "$0 COP")


class PruebasDivision(unittest.TestCase):
    def test_divide_por_partes_iguales(self) -> None:
        self.assertEqual(
            dividir_cuenta(6_000_000, ["Ana", "Luis", "Marta"]),
            {"Ana": 2_000_000, "Luis": 2_000_000, "Marta": 2_000_000},
        )

    def test_reparte_centavos_sobrantes_en_orden(self) -> None:
        pagos = dividir_cuenta(10_000_000, ["Ana", "Luis", "Marta"])
        self.assertEqual(
            pagos,
            {"Ana": 3_333_334, "Luis": 3_333_333, "Marta": 3_333_333},
        )
        self.assertEqual(sum(pagos.values()), 10_000_000)
        self.assertLessEqual(max(pagos.values()) - min(pagos.values()), 1)

    def test_reparte_un_peso_en_centavos(self) -> None:
        pagos = dividir_cuenta(100, ["Ana", "Luis", "Marta"])
        self.assertEqual(list(pagos.values()), [34, 33, 33])
        self.assertEqual(sum(pagos.values()), 100)

    def test_reparte_sobrantes_de_centavo_sin_perdidas(self) -> None:
        pagos = dividir_cuenta(10_001, ["Ana", "Luis", "Marta"])
        self.assertEqual(list(pagos.values()), [3_334, 3_334, 3_333])
        self.assertEqual(sum(pagos.values()), 10_001)

    def test_una_persona_recibe_el_total_completo(self) -> None:
        self.assertEqual(dividir_cuenta(123_456, ["Ana"]), {"Ana": 123_456})

    def test_acepta_cero_en_la_funcion_de_negocio(self) -> None:
        self.assertEqual(dividir_cuenta(0, ["Ana", "Luis"]), {"Ana": 0, "Luis": 0})

    def test_rechaza_total_y_personas_invalidos(self) -> None:
        casos_invalidos = (
            (-1, ["Ana"]),
            (True, ["Ana"]),
            (100, []),
            (100, [""]),
            (100, ["Ana", "Ana"]),
        )
        for total_centavos, personas in casos_invalidos:
            with self.subTest(total=total_centavos, personas=personas):
                with self.assertRaises(ValueError):
                    dividir_cuenta(total_centavos, personas)


class PruebasTerminal(unittest.TestCase):
    def test_muestra_distribucion_equilibrada_y_total(self) -> None:
        salida = io.StringIO()
        with redirect_stdout(salida):
            codigo = ejecutar(["100000", "Ana", "Luis", "Marta"])
        self.assertEqual(codigo, 0)
        self.assertEqual(
            salida.getvalue(),
            "Ana: $33.333,34 COP\n"
            "Luis: $33.333,33 COP\n"
            "Marta: $33.333,33 COP\n"
            "Total distribuido: $100.000 COP\n",
        )

    def test_informa_errores_de_entrada(self) -> None:
        argumentos_invalidos = (
            [],
            ["100"],
            ["cien", "Ana"],
            ["0", "Ana"],
            ["1234.567,50", "Ana", "Luis"],
        )
        for argumentos in argumentos_invalidos:
            error = io.StringIO()
            with self.subTest(argumentos=argumentos), redirect_stderr(error):
                codigo = ejecutar(argumentos)
            self.assertEqual(codigo, 2)
            self.assertIn("Error:", error.getvalue())


if __name__ == "__main__":
    unittest.main()
