import io

from export import render


def _c(estado, valor="X", cita="cita", cid="nombre"):
    return {"campoId": cid, "estado": estado, "valor": valor, "cita": cita}


def test_valor_vigente_segun_estado():
    assert render.valor_vigente(_c("confirmado"), False) == "X"
    assert render.valor_vigente(_c("editado"), False) == "X"
    assert render.valor_vigente(_c("editado", cita=None), False) == "X (ingresado manualmente)"
    assert render.valor_vigente(_c("rechazado"), True) == ""
    assert render.valor_vigente(_c("sin_evidencia", valor=None), True) == ""
    assert render.valor_vigente(_c("propuesto"), False) == ""
    assert render.valor_vigente(_c("propuesto"), True) == "X (sin confirmar)"


def test_pendientes():
    campos = [_c("propuesto"), _c("propuesto"), _c("sin_evidencia", None), _c("confirmado")]
    assert render.pendientes(campos) == {"sinConfirmar": 2, "sinEvidencia": 1}


def test_docx_y_pdf_se_generan(plantilla):
    campos = [{"campoId": "nombre", "estado": "confirmado", "valor": "Marta Lucía", "cita": "c"}]
    docx = render.generar_docx(plantilla, campos, False)
    pdf = render.generar_pdf(plantilla, campos, False)
    assert pdf.startswith(b"%PDF")

    from docx import Document

    celdas = [c.text for fila in Document(io.BytesIO(docx)).tables[0].rows for c in fila.cells]
    assert "Marta Lucía" in celdas and "Cédula" in celdas
