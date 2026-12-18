"""Bosquejo conceptual vía OpenAI (opcional: requiere OPENAI_API_KEY en el servidor)."""

from __future__ import annotations

import os

from presupuesto_core import tipo_etiqueta


def ia_disponible() -> bool:
    return os.environ.get("ENABLE_AI", "").lower() == "true" and bool(os.environ.get("OPENAI_API_KEY", "").strip())


def generar_bosquejo(
    brief: str,
    m2: float | None = None,
    tipo: str | None = None,
) -> str:
    brief = (brief or "").strip()
    if len(brief) < 10:
        raise ValueError("Describí la idea con al menos 10 caracteres.")

    if not ia_disponible():
        raise RuntimeError("missing_api_key")

    try:
        from openai import OpenAI
    except ImportError as e:
        raise RuntimeError("openai_not_installed") from e

    client = OpenAI(timeout=20.0, max_retries=0)
    contexto = []
    if m2 is not None:
        contexto.append(f"Superficie aproximada: {m2} m².")
    if tipo:
        contexto.append(f"Nivel de inversión referido: {tipo_etiqueta(tipo)}.")

    system = (
        "Sos arquitecto/a asistente en un estudio latinoamericano. "
        "Respondés siempre en español (voseo aceptable). "
        "Generás un bosquejo conceptual breve: idea rectora, volumetría o implante sugerido, "
        "materiales o atmósfera, y 3 preguntas que el estudio haría al cliente para afinar. "
        "Sin precios ni promesas legales. Máximo unas 220 palabras. Tonos profesional y claro."
    )
    user = "Idea del cliente:\n" + brief + "\n\n" + "\n".join(contexto)

    r = client.chat.completions.create(
        model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0.7,
        max_tokens=600,
    )
    text = (r.choices[0].message.content or "").strip()
    if not text:
        raise RuntimeError("empty_response")
    return text
