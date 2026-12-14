import json
from pathlib import Path

import pytest

from common import prompts, templates

CONTRATOS = Path(__file__).resolve().parents[3] / "specs" / "001-audio-to-template" / "contracts"


def test_plantillas_incluidas_son_validas():
    ids = [p["id"] for p in templates.listar()]
    assert ids == ["declaracion-testigo", "verificacion-convivencia"]


def test_plantilla_invalida_se_rechaza():
    with pytest.raises(ValueError):
        templates.validar({"id": "x", "nombre": "X", "campos": [{"id": "a", "etiqueta": "A", "pregunta": "?", "tipo": "otro"}]})


def test_obtener_inexistente():
    assert templates.obtener("no-existe") is None
    assert templates.obtener("../../etc/passwd") is None


def test_copia_de_la_herramienta_coincide_con_el_contrato():
    contrato = json.loads((CONTRATOS / "extraction-tool.json").read_text(encoding="utf-8"))
    assert prompts.herramienta() == contrato
    assert prompts.tool_config()["toolChoice"] == {"tool": {"name": "registrar_campos"}}
