from common import evidence, transcript


def _palabras(transcribe_json):
    return transcript.parsear(transcribe_json)


def _por_id(campos):
    return {c["campoId"]: c for c in campos}


def test_cita_literal_con_tildes_y_puntuacion_distintas(plantilla, transcribe_json):
    propuestos = [
        {"campoId": "nombre", "valor": "Marta Lucía Rojas", "confianza": "alta",
         "cita": "me llamo marta lucia rojas", "timestamp_segundos": 99},
    ]
    c = _por_id(evidence.procesar(propuestos, plantilla, _palabras(transcribe_json)))["nombre"]
    assert c["estado"] == "propuesto"
    assert c["confianza"] == "alta"
    assert c["valorOriginal"] == "Marta Lucía Rojas"


def test_segundo_y_hablante_se_recalculan_desde_la_transcripcion(plantilla, transcribe_json):
    propuestos = [
        {"campoId": "nombre", "valor": "Marta", "confianza": "alta",
         "cita": "Me llamo Marta", "timestamp_segundos": 999},  # el del modelo se descarta
    ]
    c = _por_id(evidence.procesar(propuestos, plantilla, _palabras(transcribe_json)))["nombre"]
    assert c["timestampSegundos"] == 3.0
    assert c["hablante"] == "spk_1"


def test_cita_con_prefijo_de_segmento_se_acepta_y_se_limpia(plantilla, transcribe_json):
    propuestos = [
        {"campoId": "nombre", "valor": "Marta", "confianza": "media",
         "cita": "[00:03 | Hablante 2] Me llamo Marta", "timestamp_segundos": 3},
    ]
    c = _por_id(evidence.procesar(propuestos, plantilla, _palabras(transcribe_json)))["nombre"]
    assert c["estado"] == "propuesto" and c["cita"] == "Me llamo Marta"


def test_cita_inventada_pasa_a_sin_evidencia(plantilla, transcribe_json):
    propuestos = [
        {"campoId": "nombre", "valor": "Pedro Pérez", "confianza": "alta",
         "cita": "Me llamo Pedro Pérez", "timestamp_segundos": 3},
    ]
    c = _por_id(evidence.procesar(propuestos, plantilla, _palabras(transcribe_json)))["nombre"]
    assert c["estado"] == "sin_evidencia"
    assert c["motivoDescarte"] == "cita_no_literal"
    assert c["valor"] is None and c["cita"] is None and c["timestampSegundos"] is None


def test_cita_parafraseada_no_se_acepta(plantilla, transcribe_json):
    propuestos = [
        {"campoId": "nombre", "valor": "Marta", "confianza": "alta",
         "cita": "la declarante se llama Marta", "timestamp_segundos": 3},
    ]
    c = _por_id(evidence.procesar(propuestos, plantilla, _palabras(transcribe_json)))["nombre"]
    assert c["estado"] == "sin_evidencia"


def test_valor_sin_cita_pasa_a_sin_evidencia(plantilla, transcribe_json):
    propuestos = [{"campoId": "nombre", "valor": "Marta", "confianza": "alta", "cita": None, "timestamp_segundos": None}]
    c = _por_id(evidence.procesar(propuestos, plantilla, _palabras(transcribe_json)))["nombre"]
    assert c["estado"] == "sin_evidencia" and c["motivoDescarte"] == "sin_cita"


def test_un_campo_por_plantilla_ignora_desconocidos_y_completa_faltantes(plantilla, transcribe_json):
    propuestos = [
        {"campoId": "no_existe", "valor": "x", "confianza": "alta", "cita": "Gracias", "timestamp_segundos": 10},
        {"campoId": "cedula", "valor": None, "confianza": None, "cita": None, "timestamp_segundos": None},
    ]
    campos = evidence.procesar(propuestos, plantilla, _palabras(transcribe_json))
    assert [c["campoId"] for c in campos] == ["nombre", "cedula", "fecha"]
    assert all(c["estado"] == "sin_evidencia" for c in campos)
    assert campos[0]["motivoDescarte"] == "campo_omitido"


def test_confianza_invalida_se_degrada_a_baja(plantilla, transcribe_json):
    propuestos = [{"campoId": "nombre", "valor": "Marta", "confianza": "segurisima",
                   "cita": "Me llamo Marta", "timestamp_segundos": 3}]
    c = _por_id(evidence.procesar(propuestos, plantilla, _palabras(transcribe_json)))["nombre"]
    assert c["confianza"] == "baja"


def test_cita_que_empieza_a_mitad_de_palabra_no_cuenta(plantilla, transcribe_json):
    propuestos = [{"campoId": "nombre", "valor": "x", "confianza": "alta",
                   "cita": "llamo Mar", "timestamp_segundos": 3}]
    c = _por_id(evidence.procesar(propuestos, plantilla, _palabras(transcribe_json)))["nombre"]
    assert c["estado"] == "sin_evidencia"
