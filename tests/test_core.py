import json
import sys
import unittest
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from scadenze.cli import main
from scadenze.core import (analizar, formato_monto, generar_ics, leer_csv,
                           parse_fecha, parse_monto, parse_ventana,
                           render_markdown)

HOY = date(2026, 12, 17)
CSV = ("nombre;monto;vencimiento;pagada\n"
       "Luz;85,40;20/12/2026;no\n"
       "Gas;137,20;10/12/2026;no\n"
       "Internet;29,99;05/12/2026;si\n"
       "Seguro;1.050,00;2027-01-15;no\n")


def resultado(csv=CSV, ventana=None):
    boletas, errores = leer_csv(csv)
    assert not errores, errores
    return analizar(boletas, hoy=HOY, ventana=ventana, errores=errores)


class TestParseo(unittest.TestCase):
    def test_monto_europeo(self):
        self.assertEqual(parse_monto("242,54"), Decimal("242.54"))
        self.assertEqual(parse_monto("1.234,56"), Decimal("1234.56"))
        self.assertEqual(parse_monto("1.234"), Decimal("1234"))
        self.assertEqual(parse_monto("29.99 €"), Decimal("29.99"))
        self.assertEqual(formato_monto(1234.5), "1.234,50")

    def test_fecha_equivalente(self):
        self.assertEqual(parse_fecha("20/12/2026"), parse_fecha("2026-12-20"))
        with self.assertRaises(ValueError):
            parse_fecha("32/13/2026")


class TestAnalisis(unittest.TestCase):
    def test_orden_y_atraso(self):
        r = resultado()
        self.assertEqual([b["nombre"] for b in r["boletas"]],
                         ["Internet", "Gas", "Luz", "Seguro"])
        gas = r["boletas"][1]
        self.assertEqual((gas["estado"], gas["dias"]), ("vencida", -7))
        self.assertEqual(r["total_vencido"], 137.20)
        self.assertEqual(r["total_pendiente"], 85.40 + 137.20 + 1050.00)
        self.assertEqual(r["vencidas_sin_pagar"], 1)

    def test_semaforo(self):
        r = resultado()
        estados = {b["nombre"]: b["estado"] for b in r["boletas"]}
        self.assertEqual(estados, {"Internet": "pagada", "Gas": "vencida",
                                   "Luz": "vence_pronto", "Seguro": "ok"})

    def test_ventana_de_pago(self):
        self.assertEqual(parse_ventana("1-15"), (1, 15))
        r = resultado(ventana=(1, 15))
        avisos = {b["nombre"]: b["aviso_ventana"] for b in r["boletas"]}
        self.assertIn("fuera de tu ventana", avisos["Luz"])   # vence dia 20
        self.assertIsNone(avisos["Gas"])                      # vence dia 10
        self.assertIsNone(avisos["Internet"])                 # ya pagada
        with self.assertRaises(ValueError):
            parse_ventana("15-1")

    def test_fila_invalida_se_reporta(self):
        boletas, errores = leer_csv(
            "nombre,monto,vencimiento\nLuz,abc,20/12/2026\nGas,10,2026-12-20\n")
        self.assertEqual(len(boletas), 1)
        self.assertEqual(len(errores), 1)
        self.assertIn("linea 2", errores[0])
        with self.assertRaises(ValueError):
            leer_csv("nombre,monto\nLuz,10\n")  # falta vencimiento


class TestSalidas(unittest.TestCase):
    def test_json_serializable(self):
        datos = json.loads(json.dumps(resultado()))
        self.assertEqual(datos["hoy"], "2026-12-17")
        self.assertEqual(datos["boletas"][1]["monto"], 137.20)

    def test_markdown(self):
        md = render_markdown(resultado(ventana=(1, 15)))
        self.assertIn("🔴 | Gas | 137,20 | 2026-12-10 | 7 dia(s) de atraso", md)
        self.assertIn("Total pendiente:** 1.272,60", md)

    def test_ics_solo_pendientes_con_alarma(self):
        ics = generar_ics(resultado(), ahora=datetime(2026, 12, 17, 12, 0, 0))
        self.assertEqual(ics.count("BEGIN:VEVENT"), 3)  # Internet pagada fuera
        self.assertEqual(ics.count("TRIGGER:-P3D"), 3)
        self.assertIn("DTSTART;VALUE=DATE:20261210", ics)
        self.assertNotIn("Internet", ics)
        self.assertIn("\r\n", ics)

    def test_cli_codigo_salida_1_si_hay_vencidas(self):
        ejemplo = Path(__file__).parent.parent / "examples" / "boletas.csv"
        codigo = main([str(ejemplo), "--hoy", "2026-12-17", "--json"])
        self.assertEqual(codigo, 1)


if __name__ == "__main__":
    unittest.main()
