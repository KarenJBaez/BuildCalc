import re
import unicodedata
from math import isfinite
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify, send_file
from io import BytesIO

load_dotenv(Path(__file__).resolve().parent / ".env")

from bosquejo_ia import generar_bosquejo, ia_disponible
from presupuesto_core import (
    VALORES_REFERENCIA_POR_M2,
    PRECIO_ADICIONAL_M2,
    calcular_resultado,
    desglose_porcentajes,
    validar_entrada,
)
from presupuesto_pdf import generar_pdf_bytes
from cotizacion import consultar_blue

app = Flask(
    __name__,
    static_folder="statics",
    static_url_path="/static",
)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024


@app.errorhandler(413)
def solicitud_demasiado_grande(_error):
    return jsonify({"error": "La solicitud es demasiado grande."}), 413


@app.route("/")
def home():
    return render_template(
        "index.html",
        valores_m2=VALORES_REFERENCIA_POR_M2,
        precio_adicional=PRECIO_ADICIONAL_M2,
        desglose_pct=desglose_porcentajes(),
        ia_bosquejo=ia_disponible(),
    )


@app.route("/api/config", methods=["GET"])
def api_config():
    return jsonify(
        {
            "ia_bosquejo": ia_disponible(),
            "moneda": "USD",
        }
    )


@app.route("/api/cotizacion", methods=["GET"])
def api_cotizacion():
    try:
        response = jsonify(consultar_blue())
    except Exception:
        app.logger.warning("No se pudo consultar la cotización de dólar blue")
        response = jsonify({"error": "No se pudo obtener la cotización automática."})
        response.status_code = 503
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/api/reglas", methods=["GET"])
def api_reglas():
    return jsonify(
        {
            "valores_m2": VALORES_REFERENCIA_POR_M2,
            "precio_adicional_m2": PRECIO_ADICIONAL_M2,
            "moneda": "USD",
            "desglose_porcentajes": desglose_porcentajes(),
        }
    )


@app.route("/calcular", methods=["POST"])
def calcular():
    if not request.is_json:
        return jsonify({"error": "Enviá los datos en formato JSON."}), 400

    data = request.get_json(silent=True)
    payload, err = validar_entrada(data)
    if err:
        body, code = err
        return jsonify(body), code

    assert payload is not None
    out = calcular_resultado(**payload)
    return jsonify(out)


@app.route("/exportar/pdf", methods=["POST"])
def exportar_pdf():
    if not request.is_json:
        return jsonify({"error": "Enviá los datos en formato JSON."}), 400

    data = request.get_json(silent=True)
    payload, err = validar_entrada(data)
    if err:
        body, code = err
        return jsonify(body), code

    assert payload is not None
    resultado = calcular_resultado(**payload)

    proyecto = data.get("proyecto") or "Presupuesto obra"
    if not isinstance(proyecto, str):
        proyecto = "Presupuesto obra"
    proyecto = " ".join(proyecto.split())[:120] or "Presupuesto obra"

    try:
        pdf_bytes = generar_pdf_bytes(proyecto, resultado)
    except Exception:
        app.logger.exception("Error generando el PDF")
        return jsonify({"error": "No se pudo generar el PDF. Revisá fuentes del sistema o contactá soporte."}), 500

    slug = unicodedata.normalize("NFKD", proyecto).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^\w\s-]", "", slug)[:40]
    slug = re.sub(r"[-\s]+", "-", slug).strip("-").lower() or "presupuesto"
    fname = f"buildcalc-{slug}-{date.today().isoformat()}.pdf"

    response = send_file(BytesIO(pdf_bytes), mimetype="application/pdf", as_attachment=True, download_name=fname)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/api/bosquejo", methods=["POST"])
def api_bosquejo():
    if not request.is_json:
        return jsonify({"error": "Enviá JSON con el campo brief."}), 400

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Enviá un objeto JSON."}), 400
    brief = data.get("brief", "")
    if not isinstance(brief, str) or not 10 <= len(brief.strip()) <= 2000:
        return jsonify({"error": "Describí la idea en entre 10 y 2000 caracteres."}), 400

    m2 = data.get("m2")
    tipo = data.get("tipo")
    m2f = None
    if m2 is not None and m2 != "":
        try:
            if isinstance(m2, bool):
                raise ValueError
            m2f = float(m2)
            if not isfinite(m2f) or not 0 < m2f <= 1_000_000:
                raise ValueError
        except (TypeError, ValueError, OverflowError):
            return jsonify({"error": "m2 debe ser numérico si se envía."}), 400

    if tipo is not None and (not isinstance(tipo, str) or tipo not in VALORES_REFERENCIA_POR_M2):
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
        return jsonify({"error": "No se pudo generar el bosquejo."}), 502
    except Exception:
        app.logger.exception("Error en el proveedor de IA")
        return jsonify({"error": "No se pudo generar el bosquejo."}), 502

    return jsonify({"texto": texto})


if __name__ == "__main__":
    app.run()
