"""Cotización de venta del dólar blue publicada por Ámbito, vía DolarApi."""
from datetime import datetime
from json import loads
from math import isfinite
from threading import Lock
from time import monotonic
from urllib.request import Request, urlopen

URL = "https://dolarapi.com/v1/ambito/dolares/blue"
TTL = 300
_cache = None
_cache_at = 0.0
_lock = Lock()


def consultar_blue():
    global _cache, _cache_at
    with _lock:
        if _cache is not None and monotonic() - _cache_at < TTL:
            return dict(_cache)
        req = Request(URL, headers={"Accept": "application/json", "User-Agent": "BuildCalcStudio/1.0"})
        with urlopen(req, timeout=5) as response:
            raw = response.read(65537)
        if len(raw) > 65536:
            raise ValueError("Respuesta demasiado grande")
        data = loads(raw)
        if not isinstance(data, dict) or isinstance(data.get("venta"), bool):
            raise ValueError("Respuesta inválida")
        venta = float(data["venta"])
        if not isfinite(venta) or not 0 < venta <= 100_000_000:
            raise ValueError("Cotización inválida")
        fecha = datetime.fromisoformat(data["fechaActualizacion"].replace("Z", "+00:00"))
        if fecha.tzinfo is None:
            raise ValueError("Fecha sin zona horaria")
        _cache = {"venta": venta, "fechaActualizacion": fecha.isoformat(), "fuente": "Ámbito Financiero (vía DolarApi)"}
        _cache_at = monotonic()
        return dict(_cache)
