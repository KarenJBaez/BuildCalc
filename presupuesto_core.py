"""Cálculo orientativo y validación de presupuestos."""
from __future__ import annotations

from math import isfinite

VALORES_REFERENCIA_POR_M2 = {
    "tradicional_base": 1300,
    "tradicional_premium": 1700,
    "seco_base": 700,
    "seco_premium": 1100,
}
ETIQUETAS = {
    "tradicional_base": "Tradicional · Base",
    "tradicional_premium": "Tradicional · Premium",
    "seco_base": "En seco con contenedor · Base",
    "seco_premium": "En seco con contenedor · Premium",
}
PRECIO_ADICIONAL_M2 = 300
ADICIONALES = {"cochera": "Cocheras", "pergola": "Pérgolas", "deck": "Decks"}
DESGLOSE = {"materiales": 0.50, "mano_obra": 0.40, "otros": 0.10}


def desglose_porcentajes() -> dict[str, int]:
    return {k: round(v * 100) for k, v in DESGLOSE.items()}


def tipo_etiqueta(tipo: str) -> str:
    return ETIQUETAS.get(tipo, tipo)


def numero(data, campo, minimo, maximo, default=None):
    valor = data.get(campo, default)
    if isinstance(valor, bool):
        raise ValueError(campo)
    try:
        valor = float(valor)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(campo) from None
    if not isfinite(valor) or not minimo <= valor <= maximo:
        raise ValueError(campo)
    return valor


def validar_entrada(data):
    if not isinstance(data, dict):
        return None, ({"error": "No se recibieron datos válidos."}, 400)
    tipo = data.get("tipo")
    if not isinstance(tipo, str) or tipo not in VALORES_REFERENCIA_POR_M2:
        return None, ({"error": "Seleccioná un sistema y nivel de construcción válido."}, 400)
    moneda = data.get("moneda", "USD")
    if moneda not in ("USD", "ARS"):
        return None, ({"error": "Seleccioná USD o ARS."}, 400)
    try:
        m2 = numero(data, "m2", 0.01, 1000000)
        extras = numero(data, "extras", 0, 1000000000, 0)
        precio = None if data.get("precio_m2") in (None, "") else numero(data, "precio_m2", 0.01, 100000000)
        cotizacion = numero(data, "cotizacion", 0.01, 100000000) if moneda == "ARS" else None
        superficies = data.get("superficies", {})
        if not isinstance(superficies, dict) or any(k not in ADICIONALES for k in superficies):
            raise ValueError("superficies")
        superficies = {k: numero(superficies, k, 0, 1000000, 0) for k in ADICIONALES}
    except ValueError as e:
        campos = {"m2": "superficie de vivienda", "extras": "otros adicionales", "precio_m2": "costo por m²",
                  "cotizacion": "cotización (ARS por USD)", "superficies": "superficies adicionales"}
        campos.update({k: v for k, v in ADICIONALES.items()})
        return None, ({"error": f"Ingresá un valor válido para {campos.get(str(e), 'los datos del proyecto')}."}, 400)
    return {"m2": m2, "tipo": tipo, "extras": extras, "precio_m2": precio,
            "superficies": superficies, "moneda": moneda, "cotizacion": cotizacion}, None


def calcular_resultado(m2, tipo, extras=0, precio_m2=None, superficies=None, moneda="USD", cotizacion=None):
    personalizado = precio_m2 is not None
    precio_usd = precio_m2 if personalizado else VALORES_REFERENCIA_POR_M2[tipo]
    factor = cotizacion if moneda == "ARS" else 1
    superficies = superficies or {}

    def convertir(valor):
        return round(valor * factor, 2)

    subtotal_usd = round(m2 * precio_usd, 2)
    subtotal = convertir(subtotal_usd)
    materiales = round(subtotal * DESGLOSE["materiales"], 2)
    mano_obra = round(subtotal * DESGLOSE["mano_obra"], 2)
    otros = round(subtotal - materiales - mano_obra, 2)
    adicionales = [
        {"tipo": k, "nombre": nombre, "m2": superficies.get(k, 0),
         "precio_m2": convertir(PRECIO_ADICIONAL_M2),
         "total": convertir(superficies.get(k, 0) * PRECIO_ADICIONAL_M2)}
        for k, nombre in ADICIONALES.items() if superficies.get(k, 0) > 0
    ]
    extras_otros = convertir(extras)
    extras_total = round(sum(a["total"] for a in adicionales) + extras_otros, 2)
    total_usd = round(subtotal_usd + sum(superficies.get(k, 0) * PRECIO_ADICIONAL_M2 for k in ADICIONALES) + extras, 2)
    return {
        "m2": m2, "tipo": tipo, "tipo_etiqueta": tipo_etiqueta(tipo),
        "precio_m2": convertir(precio_usd), "precio_m2_usd": precio_usd,
        "personalizado": personalizado, "subtotal": subtotal,
        "materiales": materiales, "mano_obra": mano_obra, "otros": otros,
        "adicionales": adicionales, "otros_adicionales": extras_otros,
        "extras": extras_total, "total": round(subtotal + extras_total, 2),
        "total_usd": total_usd, "moneda": moneda, "cotizacion": cotizacion,
        "desglose_porcentajes": desglose_porcentajes(),
    }
