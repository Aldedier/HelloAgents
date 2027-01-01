"""Pruebas unitarias para dividir cuentas en COP."""

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from dividir_cuenta.calculos import (
    calcular_propina_porcentaje,
    dividir_cuenta,
    formatear_pesos,
    parsear_monto,
)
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

    def test_calcula_propina_porcentual_con_redondeo_mitad_hacia_arriba(self) -> None:
        self.assertEqual(calcular_propina_porcentaje(50, 1), 1)
        self.assertEqual(calcular_propina_porcentaje(49, 1), 0)
        self.assertEqual(calcular_propina_porcentaje(10_000, 10), 1_000)

    def test_rechaza_porcentajes_de_propina_invalidos(self) -> None:
        for porcentaje in (0, 101, True, 1.5):
            with self.subTest(porcentaje=porcentaje), self.assertRaises(ValueError):
                calcular_propina_porcentaje(10_000, porcentaje)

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
    def test_ayuda_cli_termina_con_codigo_cero_y_sin_errores(self) -> None:
        salida = io.StringIO()
        error = io.StringIO()
        with redirect_stdout(salida), redirect_stderr(error):
            codigo = ejecutar(["--help"])

        texto_ayuda = salida.getvalue()
        self.assertEqual(codigo, 0)
        self.assertIn("Uso:", texto_ayuda)
        self.assertIn("argumentos posicionales:", texto_ayuda)
        self.assertIn("opciones:", texto_ayuda)
        self.assertIn(
            "Divide una cuenta en pesos colombianos entre varias personas.",
            texto_ayuda,
        )
        self.assertIn("--propina-porcentaje", texto_ayuda)
        self.assertIn("--propina-monto", texto_ayuda)
        for etiqueta_ingles in (
            "usage:",
            "positional arguments",
            "optional arguments",
            "options:",
        ):
            with self.subTest(etiqueta=etiqueta_ingles):
                self.assertNotIn(etiqueta_ingles, texto_ayuda.casefold())
        self.assertEqual(error.getvalue(), "")
        self.assertNotIn("traceback", texto_ayuda.casefold() + error.getvalue().casefold())
        self.assertNotIn("valueerror", texto_ayuda.casefold() + error.getvalue().casefold())

    def test_muestra_distribucion_equilibrada_y_total(self) -> None:
        salida = io.StringIO()
        with patch("builtins.input", return_value="n"), redirect_stdout(salida):
            codigo = ejecutar(["100000", "Ana", "Luis", "Marta"])
        self.assertEqual(codigo, 0)
        self.assertEqual(
            salida.getvalue(),
            "Ana: $33.333,34 COP\n"
            "Luis: $33.333,33 COP\n"
            "Marta: $33.333,33 COP\n"
            "Total distribuido: $100.000 COP\n",
        )

    def test_propina_predeterminada_del_diez_por_ciento(self) -> None:
        salida = io.StringIO()
        with patch("builtins.input", return_value="sí"), redirect_stdout(salida):
            codigo = ejecutar(["100000", "Ana", "Luis", "Marta"])

        self.assertEqual(codigo, 0)
        self.assertEqual(
            salida.getvalue(),
            "Base de la cuenta: $100.000 COP\n"
            "Propina: $10.000 COP\n"
            "Total a distribuir: $110.000 COP\n"
            "Ana: $36.666,67 COP\n"
            "Luis: $36.666,67 COP\n"
            "Marta: $36.666,66 COP\n"
            "Total distribuido: $110.000 COP\n",
        )

    def test_respuesta_no_conserva_division_sin_propina(self) -> None:
        salida = io.StringIO()
        with patch("builtins.input", return_value="no"), redirect_stdout(salida):
            codigo = ejecutar(["100000", "Ana", "Luis", "Marta"])

        self.assertEqual(codigo, 0)
        self.assertNotIn("Propina:", salida.getvalue())
        self.assertIn("Total distribuido: $100.000 COP", salida.getvalue())
        self.assertEqual(
            salida.getvalue(),
            "Ana: $33.333,34 COP\n"
            "Luis: $33.333,33 COP\n"
            "Marta: $33.333,33 COP\n"
            "Total distribuido: $100.000 COP\n",
        )

    def test_porcentaje_explicito_se_aplica_al_aceptar(self) -> None:
        salida = io.StringIO()
        with patch("builtins.input", return_value="s"), redirect_stdout(salida):
            codigo = ejecutar(
                ["--propina-porcentaje", "10", "100000", "Ana", "Luis", "Marta"]
            )

        self.assertEqual(codigo, 0)
        self.assertIn("Propina: $10.000 COP", salida.getvalue())
        self.assertIn("Total a distribuir: $110.000 COP", salida.getvalue())
        self.assertIn("Total distribuido: $110.000 COP", salida.getvalue())

    def test_monto_fijo_de_propina_se_distribuye_con_la_cuenta(self) -> None:
        salida = io.StringIO()
        with patch("builtins.input", return_value="s"), redirect_stdout(salida):
            codigo = ejecutar(
                ["--propina-monto", "5.000", "100000", "Ana", "Luis", "Marta"]
            )

        self.assertEqual(codigo, 0)
        self.assertIn("Propina: $5.000 COP", salida.getvalue())
        self.assertIn("Total a distribuir: $105.000 COP", salida.getvalue())
        self.assertIn("Ana: $35.000 COP", salida.getvalue())
        self.assertIn("Luis: $35.000 COP", salida.getvalue())
        self.assertIn("Marta: $35.000 COP", salida.getvalue())
        self.assertIn("Total distribuido: $105.000 COP", salida.getvalue())

    def test_banderas_de_propina_son_mutuamente_excluyentes(self) -> None:
        error = io.StringIO()
        with patch("builtins.input") as entrada, redirect_stderr(error):
            codigo = ejecutar(
                [
                    "--propina-porcentaje",
                    "10",
                    "--propina-monto",
                    "5000",
                    "100000",
                    "Ana",
                ]
            )

        self.assertEqual(codigo, 2)
        entrada.assert_not_called()
        self.assertIn(
            "use solo una de las opciones --propina-porcentaje o --propina-monto.",
            error.getvalue(),
        )

    def test_porcentaje_fuera_de_rango_informa_error_en_espanol(self) -> None:
        error = io.StringIO()
        with patch("builtins.input") as entrada, redirect_stderr(error):
            codigo = ejecutar(
                ["--propina-porcentaje", "101", "100000", "Ana"]
            )

        self.assertEqual(codigo, 2)
        entrada.assert_not_called()
        self.assertIn(
            "el porcentaje de propina debe estar entre 1 y 100", error.getvalue()
        )

    def test_error_de_entrada_no_interactiva_no_muestra_traceback(self) -> None:
        error = io.StringIO()
        with patch("builtins.input", side_effect=EOFError), redirect_stderr(error):
            codigo = ejecutar(["100000", "Ana"])

        self.assertEqual(codigo, 2)
        self.assertIn("se requiere responder", error.getvalue())
        self.assertNotIn("Traceback", error.getvalue())

    def test_repite_hasta_recibir_respuesta_si_o_no(self) -> None:
        salida = io.StringIO()
        error = io.StringIO()
        with (
            patch("builtins.input", side_effect=["quizás", "n"]),
            redirect_stdout(salida),
            redirect_stderr(error),
        ):
            codigo = ejecutar(["100000", "Ana"])

        self.assertEqual(codigo, 0)
        self.assertIn("Respuesta inválida", error.getvalue())
        self.assertIn("Total distribuido: $100.000 COP", salida.getvalue())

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
            self.assertTrue(error.getvalue())


if __name__ == "__main__":
    unittest.main()
