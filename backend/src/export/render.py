"""Generación del acta en Word (python-docx) y PDF (reportlab) con los valores vigentes."""
import io
from xml.sax.saxutils import escape

VACIO = "—"


def valor_vigente(campo: dict | None, incluir_sin_confirmar: bool) -> str:
    """Texto del acta para un campo (principio IV: nada de IA llega como cierto sin decisión humana)."""
    if not campo:
        return ""
    estado, valor = campo.get("estado"), campo.get("valor")
    if not valor:
        return ""
    if estado == "confirmado":
        return valor
    if estado == "editado":
        return valor if campo.get("cita") else f"{valor} (ingresado manualmente)"
    if estado == "propuesto" and incluir_sin_confirmar:
        return f"{valor} (sin confirmar)"
    return ""  # rechazado, sin_evidencia o propuesto sin pedir incluirlo


def pendientes(campos: list[dict]) -> dict:
    return {
        "sinConfirmar": sum(1 for c in campos if c.get("estado") == "propuesto"),
        "sinEvidencia": sum(1 for c in campos if c.get("estado") == "sin_evidencia"),
    }


def filas(plantilla: dict, campos: list[dict], incluir_sin_confirmar: bool) -> list[tuple[str, str]]:
    por_id = {c["campoId"]: c for c in campos}
    return [
        (c["etiqueta"], valor_vigente(por_id.get(c["id"]), incluir_sin_confirmar) or VACIO)
        for c in plantilla["campos"]
    ]


def generar_docx(plantilla: dict, campos: list[dict], incluir_sin_confirmar: bool) -> bytes:
    from docx import Document

    doc = Document()
    doc.add_heading(plantilla["nombre"], 0)
    if plantilla.get("descripcion"):
        doc.add_paragraph(plantilla["descripcion"])
    tabla = doc.add_table(rows=0, cols=2)
    tabla.style = "Table Grid"
    for etiqueta, valor in filas(plantilla, campos, incluir_sin_confirmar):
        celdas = tabla.add_row().cells
        celdas[0].text = etiqueta
        celdas[1].text = valor
        for run in celdas[0].paragraphs[0].runs:
            run.bold = True
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def generar_pdf(plantilla: dict, campos: list[dict], incluir_sin_confirmar: bool) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    estilos = getSampleStyleSheet()
    elementos = [Paragraph(escape(plantilla["nombre"]), estilos["Title"])]
    if plantilla.get("descripcion"):
        elementos += [Paragraph(escape(plantilla["descripcion"]), estilos["Normal"]), Spacer(1, 0.5 * cm)]
    datos = [
        [Paragraph(f"<b>{escape(e)}</b>", estilos["Normal"]), Paragraph(escape(v), estilos["Normal"])]
        for e, v in filas(plantilla, campos, incluir_sin_confirmar)
    ]
    tabla = Table(datos, colWidths=[6 * cm, 11 * cm])
    tabla.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    elementos.append(tabla)
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, title=plantilla["nombre"]).build(elementos)
    return buf.getvalue()
