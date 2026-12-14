import json

import pytest

PLANTILLA = {
    "id": "demo",
    "nombre": "Demo",
    "campos": [
        {"id": "nombre", "etiqueta": "Nombre", "pregunta": "Nombre", "tipo": "texto"},
        {"id": "cedula", "etiqueta": "Cédula", "pregunta": "Cédula", "tipo": "texto"},
        {"id": "fecha", "etiqueta": "Fecha", "pregunta": "Fecha", "tipo": "fecha"},
    ],
}


def _items(frases):
    """Genera un JSON de Transcribe sintético. frases: [(hablante, [palabras], inicio_s)]."""
    items, segs = [], []
    for hablante, palabras, t in frases:
        seg_items = []
        for p in palabras:
            ini, fin = f"{t:.2f}", f"{t + 0.4:.2f}"
            texto = p.rstrip(",.?")
            items.append(
                {"type": "pronunciation", "start_time": ini, "end_time": fin, "alternatives": [{"content": texto}]}
            )
            seg_items.append({"start_time": ini, "end_time": fin, "speaker_label": hablante})
            if p != texto:
                items.append({"type": "punctuation", "alternatives": [{"content": p[len(texto):]}]})
            t += 0.5
        segs.append({"speaker_label": hablante, "items": seg_items})
    return {"results": {"items": items, "speaker_labels": {"segments": segs}}}


@pytest.fixture
def plantilla():
    return json.loads(json.dumps(PLANTILLA))


@pytest.fixture
def transcribe_json():
    return _items(
        [
            ("spk_0", "¿Cómo se llama usted?".split(), 0.0),
            ("spk_1", "Me llamo Marta Lucía Rojas, y mi cédula es 45678912.".split(), 3.0),
            ("spk_0", "Gracias.".split(), 10.0),
        ]
    )
