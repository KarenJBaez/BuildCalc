import re
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify, Response

load_dotenv(Path(__file__).resolve().parent / ".env")

from bosquejo_ia import generar_bosquejo, ia_disponible
from presupuesto_core import (
    VALORES_REFERENCIA_POR_M2,
    calcular_resultado,
    desglose_porcentajes,
    validar_entrada,
)
from presupuesto_pdf import generar_pdf_bytes

app = Flask(
    __name__,
    static_folder="statics",
    static_url_path="/static",
)


@app.route("/")
def home():
    return render_template(
        "index.html",
        valores_m2=VALORES_REFERENCIA_POR_M2,
        desglose_pct=desglose_porcentajes(),
        ia_bosquejo=ia_disponible(),
    )


@app.route("/api/config", methods=["GET"])
def api_config():
    return jsonify(
        {
            "ia_bosquejo": ia_disponible(),
            "moneda": "ARS",
        }
    )


@app.route("/api/reglas", methods=["GET"])
def api_reglas():
    return jsonify(
        {
            "valores_m2": VALORES_REFERENCIA_POR_M2,
            "desglose_porcentajes": desglose_porcentajes(),
        }
    )


@app.route("/calcular", methods=["POST"])
def calcular():
    if not request.is_json:
        return jsonify({"error": "Enviá los datos en formato JSON."}), 400

    data = request.get_json(silent=True)
    payload, err = validar_entrada(data or {})
    if err:
        body, code = err
        return jsonify(body), code

    assert payload is not None
    out = calcular_resultado(payload["m2"], payload["tipo"], payload["extras"])
    return jsonify(out)


@app.route("/exportar/pdf", methods=["POST"])
def exportar_pdf():
    if not request.is_json:
        return jsonify({"error": "Enviá los datos en formato JSON."}), 400

    data = request.get_json(silent=True) or {}
    payload, err = validar_entrada(data)
    if err:
        body, code = err
        return jsonify(body), code

    assert payload is not None
    resultado = calcular_resultado(payload["m2"], payload["tipo"], payload["extras"])

    proyecto = data.get("proyecto") or "Presupuesto obra"
    if not isinstance(proyecto, str):
        proyecto = "Presupuesto obra"
    proyecto = proyecto.strip()[:120] or "Presupuesto obra"

    try:
        pdf_bytes = generar_pdf_bytes(proyecto, resultado)
    except Exception:
        return jsonify({"error": "No se pudo generar el PDF. Revisá fuentes del sistema o contactá soporte."}), 500

    slug = re.sub(r"[^\w\s-]", "", proyecto, flags=re.UNICODE)[:40]
    slug = re.sub(r"[-\s]+", "-", slug).strip("-").lower() or "presupuesto"
    fname = f"buildcalc-{slug}-{date.today().isoformat()}.pdf"

    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{fname}"',
            "Cache-Control": "no-store",
        },
    )


@app.route("/api/bosquejo", methods=["POST"])
def api_bosquejo():
    if not request.is_json:
        return jsonify({"error": "Enviá JSON con el campo brief."}), 400

    data = request.get_json(silent=True) or {}
    brief = data.get("brief", "")

    m2 = data.get("m2")
    tipo = data.get("tipo")
    m2f = None
    if m2 is not None and m2 != "":
        try:
            m2f = float(m2)
        except (TypeError, ValueError):
            return jsonify({"error": "m2 debe ser numérico si se envía."}), 400

    if tipo is not None and tipo not in VALORES_REFERENCIA_POR_M2:
        return jsonify({"error": "tipo inválido."}), 400

    try:
        texto = generar_bosquejo(brief, m2=m2f, tipo=tipo)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except RuntimeError as e:
        code = str(e)
        if code == "missing_api_key":
            return jsonify(
                {
                    "error": "La función de IA no está configurada en el servidor.",
                    "code": "missing_api_key",
                }
            ), 503
        if code == "openai_not_installed":
            return jsonify({"error": "Falta instalar dependencias de IA en el servidor."}), 500
        return jsonify({"error": "No se pudo generar el bosquejo.", "code": code}), 502

    return jsonify({"texto": texto})


if __name__ == "__main__":
    app.run(debug=True)
