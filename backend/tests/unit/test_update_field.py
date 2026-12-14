import pytest

from common import http
from update_field.handler import aplicar_accion


def _campo(**kw):
    base = {
        "campoId": "nombre", "valor": "Marta", "confianza": "alta", "cita": "Me llamo Marta",
        "timestampSegundos": 3.0, "hablante": "spk_1", "estado": "propuesto",
        "valorOriginal": "Marta", "motivoDescarte": None,
    }
    base.update(kw)
    return base


def test_confirmar():
    assert aplicar_accion(_campo(), "confirmar")["estado"] == "confirmado"


def test_editar_conserva_valor_original_y_cita():
    c = aplicar_accion(_campo(), "editar", "  Marta Lucía  ")
    assert c["estado"] == "editado" and c["valor"] == "Marta Lucía"
    assert c["valorOriginal"] == "Marta" and c["cita"] == "Me llamo Marta"
    assert c["timestampSegundos"] == 3.0


def test_rechazar_conserva_datos_originales():
    c = aplicar_accion(_campo(), "rechazar")
    assert c["estado"] == "rechazado" and c["valor"] == "Marta" and c["cita"] == "Me llamo Marta"


@pytest.mark.parametrize("valor", [None, "", "   ", 5])
def test_editar_sin_valor_es_400(valor):
    with pytest.raises(http.HttpError) as e:
        aplicar_accion(_campo(), "editar", valor)
    assert e.value.status == 400


def test_accion_invalida_es_400():
    with pytest.raises(http.HttpError) as e:
        aplicar_accion(_campo(), "borrar")
    assert e.value.status == 400


def test_sin_evidencia_completado_a_mano_pasa_a_editado_sin_cita():
    vacio = _campo(valor=None, confianza=None, cita=None, timestampSegundos=None, hablante=None,
                   estado="sin_evidencia", valorOriginal=None)
    c = aplicar_accion(vacio, "editar", "Observación manual")
    assert c["estado"] == "editado" and c["cita"] is None and c["valorOriginal"] is None


@pytest.mark.parametrize("accion", ["confirmar", "rechazar"])
def test_confirmar_o_rechazar_sin_evidencia_es_409(accion):
    vacio = _campo(valor=None, cita=None, estado="sin_evidencia")
    with pytest.raises(http.HttpError) as e:
        aplicar_accion(vacio, accion)
    assert e.value.status == 409


def test_confirmar_un_editado_conserva_editado():
    assert aplicar_accion(_campo(estado="editado"), "confirmar")["estado"] == "editado"
