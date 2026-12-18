"""Lógica compartida de presupuesto (cálculo y validación)."""

from __future__ import annotations

from math import isfinite

VALORES_REFERENCIA_POR_M2 = {
    "economico": 800,
    "medio": 1200,
    "premium": 2000,
}

DESGLOSE = {
    "materiales": 0.50,
    "mano_obra": 0.40,
    "otros": 0.10,
}


def desglose_porcentajes() -> dict[str, int]:
    return {k: round(v * 100) for k, v in DESGLOSE.items()}


def tipo_etiqueta(tipo: str) -> str:
    return {"economico": "Económico", "medio": "Medio", "premium": "Premium"}.get(
        tipo, tipo
    )


def validar_entrada(data: dict) -> tuple[dict | None, tuple[dict, int] | None]:
    """
    Devuelve (payload_ok, None) o (None, (json_error, status_code)).
    payload_ok: m2 float, tipo str, extras float
    """
    if not isinstance(data, dict):
        return None, ({"error": "No se recibieron datos válidos."}, 400)

    try:
        if isinstance(data.get("m2"), bool):
            raise ValueError
        m2 = float(data.get("m2"))
    except (TypeError, ValueError, OverflowError):
        return None, ({"error": "Los metros cuadrados deben ser un número válido."}, 400)

    if not isfinite(m2) or m2 <= 0:
        return None, ({"error": "Los metros cuadrados deben ser mayores a cero."}, 400)
    if m2 > 1_000_000:
        return None, ({"error": "El valor de metros cuadrados es demasiado grande."}, 400)

    tipo = data.get("tipo")
    if not isinstance(tipo, str) or tipo not in VALORES_REFERENCIA_POR_M2:
        return None, ({"error": "Seleccioná un tipo de obra válido."}, 400)

    try:
        if isinstance(data.get("extras"), bool):
            raise ValueError
        extras = float(data.get("extras", 0))
    except (TypeError, ValueError, OverflowError):
        return None, ({"error": "Los extras deben ser un número válido."}, 400)

    if not isfinite(extras) or extras < 0:
        return None, ({"error": "Los extras no pueden ser negativos."}, 400)
    if extras > 1_000_000_000:
        return None, ({"error": "El monto de extras es demasiado grande."}, 400)

    precio_m2 = data.get("precio_m2")
    if precio_m2 is not None and precio_m2 != "":
        try:
            if isinstance(precio_m2, bool):
                raise ValueError
            precio_m2 = float(precio_m2)
        except (TypeError, ValueError, OverflowError):
            return None, ({"error": "Ingresá un costo por m² válido."}, 400)
        if not isfinite(precio_m2) or not 0 < precio_m2 <= 100_000_000:
            return None, ({"error": "El costo por m² debe ser positivo y no superar $100.000.000."}, 400)
    else:
        precio_m2 = None

    return {"m2": m2, "tipo": tipo, "extras": extras, "precio_m2": precio_m2}, None


def calcular_resultado(m2: float, tipo: str, extras: float, precio_m2: float | None = None) -> dict:
    es_demo = precio_m2 is None
    if es_demo:
        precio_m2 = VALORES_REFERENCIA_POR_M2[tipo]
    subtotal = round(m2 * precio_m2)
    materiales = round(subtotal * DESGLOSE["materiales"])
    mano_obra = round(subtotal * DESGLOSE["mano_obra"])
    otros = subtotal - materiales - mano_obra
    extras_int = round(extras)
    total = subtotal + extras_int
    pct = desglose_porcentajes()

    return {
        "m2": m2,
        "tipo": tipo,
        "precio_m2": precio_m2,
        "es_demo": es_demo,
        "subtotal": subtotal,
        "materiales": materiales,
        "mano_obra": mano_obra,
        "otros": otros,
        "extras": extras_int,
        "total": total,
        "moneda": "ARS",
        "desglose_porcentajes": pct,
    }
