"""Generación de PDF del presupuesto (fpdf2 + fuente Unicode del sistema o embebida)."""

from __future__ import annotations

import os
import sys
from datetime import date
from pathlib import Path

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from presupuesto_core import tipo_etiqueta

ROOT = Path(__file__).resolve().parent
BUNDLED_FONT = ROOT / "statics" / "fonts" / "DejaVuSans.ttf"


def _resolver_fuente_unicode() -> tuple[str, str] | None:
    candidatos: list[Path] = []
    if BUNDLED_FONT.exists():
        candidatos.append(BUNDLED_FONT)
    dejavu = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    if dejavu.exists():
        candidatos.append(dejavu)
    if sys.platform == "win32":
        windir = os.environ.get("WINDIR", "C:\\Windows")
        for nombre in ("arial.ttf", "calibri.ttf", "segoeui.ttf"):
            p = Path(windir) / "Fonts" / nombre
            if p.exists():
                candidatos.append(p)
                break
    if not candidatos:
        return None
    p = candidatos[0]
    return str(p), "BuildCalcFont"


def _fmt_moneda(n: int | float, moneda: str) -> str:
    s = f"{n:,.2f}" if n % 1 else f"{n:,.0f}"
    s = s.replace(",", "_").replace(".", ",").replace("_", ".")
    return f"{moneda} {s}"


class PresupuestoPDF(FPDF):
    def __init__(self, proyecto: str, datos: dict):
        super().__init__(unit="mm", format="A4")
        self.proyecto = (proyecto or "Proyecto").strip()[:120] or "Proyecto"
        self.datos = datos
        self._unicode_font_name = "helvetica"
        self._font_ready = False
        self.set_margins(18, 18, 18)
        self.set_auto_page_break(auto=True, margin=20)

    def _ensure_font(self) -> None:
        if self._font_ready:
            self.set_font(self._unicode_font_name, "", 10)
            return
        resolved = _resolver_fuente_unicode()
        if resolved:
            path, name = resolved
            self.add_font(name, "", path)
            self._unicode_font_name = name
        self.set_font(self._unicode_font_name, "", 10)
        self._font_ready = True

    def header(self) -> None:
        self._ensure_font()
        self.set_fill_color(34, 34, 34)
        self.rect(0, 0, 210, 26, style="F")
        self.set_text_color(255, 255, 255)
        self.set_xy(18, 7)
        self.set_font(self._unicode_font_name, "", 15)
        self.cell(0, 6, "BuildCalc", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font(self._unicode_font_name, "", 9)
        self.set_x(18)
        self.cell(0, 5, "Presupuesto orientativo de obra")
        self.set_text_color(28, 27, 25)
        self.set_y(30)

    def footer(self) -> None:
        self._ensure_font()
        self.set_y(-18)
        self.set_font(self._unicode_font_name, "", 8)
        self.set_text_color(92, 88, 82)
        self.multi_cell(
            0,
            4,
            f"Estimación en {self.datos['moneda']}. No reemplaza pliegos, mediciones ni cotizaciones "
            "de proveedores. Documento generado con BuildCalc.",
            align="C",
        )
        self.set_text_color(28, 27, 25)
        self.cell(0, 4, f"Página {self.page_no()}", align="C")

    def render(self) -> bytes:
        self.add_page()
        self._ensure_font()
        d = self.datos
        pct = d["desglose_porcentajes"]
        def fmt(n):
            return _fmt_moneda(n, d["moneda"])
        hoy = date.today().strftime("%d/%m/%Y")

        self.set_font(self._unicode_font_name, "", 12)
        self.multi_cell(0, 7, self.proyecto, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font(self._unicode_font_name, "", 10)
        self.set_text_color(92, 88, 82)
        self.cell(0, 6, f"Fecha: {hoy}")
        self.ln(8)
        self.multi_cell(0, 5, "Costo por m² ingresado por el usuario." if d["personalizado"] else "Estimación con precios de referencia.", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        if d["moneda"] == "ARS":
            self.multi_cell(0, 5, f"Cotización ingresada: {fmt(d['cotizacion'])} por USD. Equivalente: {_fmt_moneda(d['total_usd'], 'USD')}.", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(4)
        self.set_text_color(28, 27, 25)

        self.set_font(self._unicode_font_name, "", 10)
        filas = [
            ("Superficie estimada", f"{d['m2']} m²"),
            ("Tipo de obra", tipo_etiqueta(d["tipo"])),
            ("Referencia aplicada", fmt(d["precio_m2"]) + " / m²"),
            ("Subtotal (m² × referencia)", fmt(d["subtotal"])),
            (
                f"Materiales ({pct['materiales']} % orientativo)",
                fmt(d["materiales"]),
            ),
            (
                f"Mano de obra ({pct['mano_obra']} % orientativo)",
                fmt(d["mano_obra"]),
            ),
            (f"Otros ({pct['otros']} % orientativo)", fmt(d["otros"])),
            *[(f"{a['nombre']} ({a['m2']:g} m²)", fmt(a["total"])) for a in d["adicionales"]],
            ("Otros adicionales", fmt(d["otros_adicionales"])),
        ]

        for label, valor in filas:
            self.set_fill_color(244, 244, 244)
            self.cell(95, 8, label, border="B", fill=True)
            self.cell(79, 8, valor, border="B", align="R", fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        self.ln(6)
        self.set_fill_color(34, 34, 34)
        self.set_text_color(255, 255, 255)
        self.set_font(self._unicode_font_name, "", 11)
        self.cell(95, 10, "Total estimado", fill=True)
        self.cell(79, 10, fmt(d["total"]), align="R", fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(28, 27, 25)

        raw = self.output()
        if isinstance(raw, str):
            return raw.encode("latin-1")
        return raw


def generar_pdf_bytes(proyecto: str, datos: dict) -> bytes:
    pdf = PresupuestoPDF(proyecto=proyecto, datos=datos)
    return pdf.render()
