import unittest
from unittest.mock import patch
from app import app
from presupuesto_core import calcular_resultado, validar_entrada


class PresupuestoTests(unittest.TestCase):
    def test_desglose_demo(self):
        r = calcular_resultado(100, "medio", 15000)
        self.assertEqual(r["total"], 135000)
        self.assertEqual(r["materiales"] + r["mano_obra"] + r["otros"], r["subtotal"])
        self.assertTrue(r["es_demo"])

    def test_costo_propio(self):
        r = calcular_resultado(50, "premium", 15000, 650000)
        self.assertEqual(r["total"], 32515000)
        self.assertFalse(r["es_demo"])

    def test_validacion(self):
        for dato in [
            [], None, {"m2": 0, "tipo": "medio"},
            {"m2": "NaN", "tipo": "medio"}, {"m2": True, "tipo": "medio"},
            {"m2": 50, "tipo": []}, {"m2": 50, "tipo": "otro"},
            {"m2": 50, "tipo": "medio", "extras": "inf"},
            {"m2": 50, "tipo": "medio", "extras": -1},
            {"m2": 50, "tipo": "medio", "precio_m2": "NaN"},
            {"m2": 50, "tipo": "medio", "precio_m2": 0},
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
        for ruta in ("/static/IMG/logo.svg", "/static/Js/script.js", "/static/css/styles.css", "/static/IMG/hero.jpg", "/static/IMG/casa-contemporanea.webp"):
            self.assertIn(ruta, response.get_data(as_text=True))
            with self.client.get(ruta) as asset:
                self.assertEqual(asset.status_code, 200)

    def test_calculo(self):
        response = self.client.post("/calcular", json={"m2": 60, "tipo": "medio", "precio_m2": 500000, "extras": 20000})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["total"], 30020000)

    def test_pdf(self):
        response = self.client.post("/exportar/pdf", json={"m2": 60, "tipo": "medio", "proyecto": "Vivienda Ñandú — Lote 5"})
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
