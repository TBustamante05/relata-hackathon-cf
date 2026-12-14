from common import transcript


def test_parsear_palabras_con_hablante_y_puntuacion(transcribe_json):
    palabras = transcript.parsear(transcribe_json)
    assert palabras[0] == {"texto": "¿Cómo", "inicio": 0.0, "fin": 0.4, "hablante": "spk_0"}
    assert palabras[3]["texto"] == "usted?"
    marta = next(p for p in palabras if p["texto"] == "Marta")
    assert marta["hablante"] == "spk_1" and marta["inicio"] == 4.0


def test_segmentos_por_hablante(transcribe_json):
    segs = transcript.segmentos(transcript.parsear(transcribe_json))
    assert [s["hablante"] for s in segs] == ["spk_0", "spk_1", "spk_0"]
    assert segs[1]["texto"].startswith("Me llamo Marta")


def test_segmentos_corta_por_pausa_mayor_a_1_5_s():
    palabras = [
        {"texto": "uno", "inicio": 0.0, "fin": 0.5, "hablante": "spk_0"},
        {"texto": "dos", "inicio": 1.0, "fin": 1.5, "hablante": "spk_0"},  # pausa 0.5 → une
        {"texto": "tres", "inicio": 4.0, "fin": 4.5, "hablante": "spk_0"},  # pausa 2.5 → corta
    ]
    segs = transcript.segmentos(palabras)
    assert [s["texto"] for s in segs] == ["uno dos", "tres"]


def test_formatear_mmss_y_hablante():
    segs = [{"inicio": 75.9, "fin": 80, "hablante": "spk_1", "texto": "hola"}]
    assert transcript.formatear(segs) == "[01:15 | Hablante 2] hola"


def test_transcripcion_vacia_falla():
    import pytest

    with pytest.raises(ValueError):
        transcript.parsear({"results": {"items": []}})
