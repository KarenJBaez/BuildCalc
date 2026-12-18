import unittest
from unittest.mock import patch
from app import app
from presupuesto_core import calcular_resultado, validar_entrada


class PresupuestoTests(unittest.TestCase):
    def test_cuatro_tarifas(self):
        for tipo, precio in [("tradicional_base", 1300), ("tradicional_premium", 1700), ("seco_base", 700), ("seco_premium", 1100)]:
            with self.subTest(tipo=tipo):
                r = calcular_resultado(100, tipo)
                self.assertEqual(r["total"], 100 * precio)
                self.assertEqual(r["materiales"] + r["mano_obra"] + r["otros"], r["subtotal"])

    def test_adicionales_y_conversion(self):
        r = calcular_resultado(100, "tradicional_base", superficies={"cochera": 20, "pergola": 10, "deck": 5}, moneda="ARS", cotizacion=1200)
        self.assertEqual(r["total_usd"], 140500)
        self.assertEqual(r["total"], 168600000)
        self.assertEqual(r["extras"], 12600000)
        self.assertEqual(len(r["adicionales"]), 3)
        self.assertEqual(r["moneda"], "ARS")

    def test_no_acepta_precio_propio(self):
        payload, err = validar_entrada({"m2": 50, "tipo": "tradicional_premium", "precio_m2": 650000})
        self.assertIsNone(payload)
        self.assertEqual(err[1], 400)

    def test_validacion(self):
        for dato in [
            [], None, {"m2": 0, "tipo": "tradicional_base"},
            {"m2": "NaN", "tipo": "tradicional_base"}, {"m2": True, "tipo": "tradicional_base"},
            {"m2": 50, "tipo": []}, {"m2": 50, "tipo": "otro"},
            {"m2": 50, "tipo": "tradicional_base", "extras": "inf"},
            {"m2": 50, "tipo": "tradicional_base", "extras": -1},
            {"m2": 50, "tipo": "tradicional_base", "precio_m2": "NaN"},
            {"m2": 50, "tipo": "tradicional_base", "precio_m2": 0},
            {"m2": 50, "tipo": "tradicional_base", "moneda": "ARS"},
            {"m2": 50, "tipo": "tradicional_base", "moneda": "ARS", "cotizacion": -1},
            {"m2": 50, "tipo": "tradicional_base", "superficies": {"deck": -1}},
        ]:
            with self.subTest(dato=dato):
                _, error = validar_entrada(dato)
                self.assertEqual(error[1], 400)


class APITests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_pagina_y_estaticos(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('id="precio-m2"', response.get_data(as_text=True))
        for ruta in ("/static/IMG/logo.svg", "/static/Js/script.js", "/static/css/styles.css", "/static/IMG/hero.jpg", "/static/IMG/casa-dos-plantas.webp"):
            self.assertIn(ruta, response.get_data(as_text=True))
            with self.client.get(ruta) as asset:
                self.assertEqual(asset.status_code, 200)

    def test_calculo(self):
        response = self.client.post("/calcular", json={"m2": 60, "tipo": "tradicional_base", "extras": 20000})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["total"], 98000)

    def test_pdf(self):
        response = self.client.post("/exportar/pdf", json={"m2": 60, "tipo": "tradicional_base", "proyecto": "Vivienda Ñandú — Lote 5", "moneda":"ARS", "cotizacion": 1200, "superficies": {"cochera": 20, "pergola": 10, "deck": 5}})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "application/pdf")
        self.assertTrue(response.data.startswith(b"%PDF"))
        self.assertIn("attachment", response.headers["Content-Disposition"])

    def test_errores_json(self):
        for ruta in ("/calcular", "/exportar/pdf", "/api/bosquejo"):
            for dato in ("[]", "true", '{"m2":"NaN","tipo":[]}', '{"brief":[]}'):
                with self.subTest(ruta=ruta, dato=dato):
                    self.assertEqual(self.client.post(ruta, data=dato, content_type="application/json").status_code, 400)

    def test_ia_desactivada(self):
        with patch.dict("os.environ", {"ENABLE_AI": "false", "OPENAI_API_KEY": "test"}):
            self.assertFalse(self.client.get("/api/config").json["ia_bosquejo"])
            result = self.client.post("/api/bosquejo", json={"brief": "Casa de una planta"})
            self.assertEqual(result.status_code, 503)


if __name__ == "__main__":
    unittest.main()
