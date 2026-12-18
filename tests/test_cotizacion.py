import io
import json
import unittest
from unittest.mock import patch
from app import app
import cotizacion


class CotizacionTests(unittest.TestCase):
    def setUp(self):
        cotizacion._cache = None
        cotizacion._cache_at = 0

    def test_fuente_y_cache(self):
        data = {"venta": 1500.5, "fechaActualizacion": "2026-12-18T16:00:00Z"}
        with patch("cotizacion.urlopen", return_value=io.BytesIO(json.dumps(data).encode())) as fetch:
            self.assertEqual(cotizacion.consultar_blue()["venta"], 1500.5)
            self.assertEqual(cotizacion.consultar_blue()["fuente"], "Ámbito Financiero (vía DolarApi)")
            self.assertEqual(fetch.call_count, 1)

    def test_rechaza_cotizacion_invalida(self):
        for venta in [0, -1, "NaN", True]:
            with self.subTest(venta=venta):
                data = {"venta": venta, "fechaActualizacion": "2026-12-18T16:00:00Z"}
                with patch("cotizacion.urlopen", return_value=io.BytesIO(json.dumps(data).encode())):
                    with self.assertRaises(ValueError):
                        cotizacion.consultar_blue()

    def test_api_disponible_y_alternativa_manual(self):
        with patch("app.consultar_blue", return_value={"venta": 1500, "fechaActualizacion": "2026-12-18T16:00:00+00:00", "fuente": "Ámbito Financiero (vía DolarApi)"}):
            response = app.test_client().get("/api/cotizacion")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json["venta"], 1500)
            self.assertEqual(response.headers["Cache-Control"], "no-store")
        with patch("app.consultar_blue", side_effect=OSError):
            self.assertEqual(app.test_client().get("/api/cotizacion").status_code, 503)


if __name__ == "__main__":
    unittest.main()
