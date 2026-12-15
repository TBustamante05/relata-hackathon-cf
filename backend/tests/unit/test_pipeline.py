"""Flujo de las Lambdas con DynamoDB y S3 simulados (moto); Transcribe, Bedrock y Lambda con dobles."""
import json
import uuid

import boto3
import pytest
from moto import mock_aws

from common import db


@pytest.fixture
def aws(monkeypatch):
    for k, v in {
        "AWS_DEFAULT_REGION": "us-east-1", "AWS_ACCESS_KEY_ID": "x", "AWS_SECRET_ACCESS_KEY": "x",
        "TABLE_NAME": "casos", "AUDIO_BUCKET": "audio-b", "TRANSCRIPTS_BUCKET": "trans-b",
        "ACTAS_BUCKET": "actas-b", "MODEL_ID": "modelo", "TRANSCRIBE_LANGUAGE_CODE": "es-US", "EXTRACT_FUNCTION_NAME": "extract-fn",
    }.items():
        monkeypatch.setenv(k, v)
    with mock_aws():
        boto3.resource("dynamodb").create_table(
            TableName="casos", BillingMode="PAY_PER_REQUEST",
            AttributeDefinitions=[{"AttributeName": "jobId", "AttributeType": "S"}],
            KeySchema=[{"AttributeName": "jobId", "KeyType": "HASH"}],
        )
        s3 = boto3.client("s3")
        for b in ("audio-b", "trans-b", "actas-b"):
            s3.create_bucket(Bucket=b)
        db.reset_cache()
        yield s3
        db.reset_cache()


def _evento(metodo, ruta, job_id=None, body=None, **params):
    return {
        "requestContext": {"http": {"method": metodo}},
        "pathParameters": ({"jobId": job_id, **params} if job_id else None),
        "body": json.dumps(body) if body is not None else None,
    }


def test_crear_job_valida_y_devuelve_post_prefirmado(aws):
    from create_job import handler as h

    ok = h.handler(_evento("POST", "/jobs", body={
        "plantillaId": "declaracion-testigo", "nombreArchivo": "mi entrevista.mp3", "contentType": "audio/mpeg"}), None)
    cuerpo = json.loads(ok["body"])
    assert ok["statusCode"] == 201
    assert "content-length-range" in json.dumps(cuerpo) or cuerpo["upload"]["fields"]["key"].startswith("audio/")
    assert cuerpo["upload"]["fields"]["key"] == f"audio/{cuerpo['jobId']}/mi_entrevista.mp3"
    assert db.obtener(cuerpo["jobId"])["estado"] == "SUBIDO"

    for malo in (
        {"plantillaId": "nope", "nombreArchivo": "a.mp3", "contentType": "audio/mpeg"},
        {"plantillaId": "declaracion-testigo", "nombreArchivo": "a.txt", "contentType": "text/plain"},
        {"plantillaId": "declaracion-testigo", "nombreArchivo": "", "contentType": "audio/mpeg"},
    ):
        r = h.handler(_evento("POST", "/jobs", body=malo), None)
        assert r["statusCode"] == 400 and "mensaje" in json.loads(r["body"])

    r = h.handler({"body": "{no es json"}, None)
    assert r["statusCode"] == 400


def test_transiciones_condicionales_un_solo_ganador(aws):
    db.crear_caso("j1", "declaracion-testigo", "audio/j1/a.mp3", "a.mp3")
    assert db.transicion("j1", "SUBIDO", "TRANSCRIBIENDO") is True
    assert db.transicion("j1", "TRANSCRIBIENDO", "EXTRAYENDO") is True
    assert db.transicion("j1", "TRANSCRIBIENDO", "EXTRAYENDO") is False
    with pytest.raises(ValueError):
        db.transicion("j1", "LISTO", "SUBIDO")


def test_flujo_completo_extract_get_update_export(aws, monkeypatch, transcribe_json):
    from export import handler as exp
    from extract import handler as ext
    from get_job import handler as gj
    from update_field import handler as uf

    job = str(uuid.uuid4())
    db.crear_caso(job, "declaracion-testigo", f"audio/{job}/a.mp3", "a.mp3")
    assert db.transicion(job, "SUBIDO", "TRANSCRIBIENDO", {"transcripcionKey": f"{job}.json"})
    aws.put_object(Bucket="audio-b", Key=f"audio/{job}/a.mp3", Body=b"x")
    aws.put_object(Bucket="trans-b", Key=f"{job}.json", Body=json.dumps(transcribe_json).encode())

    lanzadas = []

    class FakeTranscribe:
        def get_transcription_job(self, TranscriptionJobName):
            return {"TranscriptionJob": {"TranscriptionJobStatus": "COMPLETED"}}

    class FakeLambda:
        def invoke(self, **kw):
            lanzadas.append(json.loads(kw["Payload"]))

    monkeypatch.setattr(gj, "_transcribe", lambda: FakeTranscribe())
    monkeypatch.setattr(gj, "_lambda", lambda: FakeLambda())

    # Dos polls simultáneos: solo uno lanza extract.
    r1 = json.loads(gj.handler(_evento("GET", "/jobs/x", job), None)["body"])
    r2 = json.loads(gj.handler(_evento("GET", "/jobs/x", job), None)["body"])
    assert r1["estado"] == "EXTRAYENDO" and r2["estado"] == "EXTRAYENDO"
    assert lanzadas == [{"jobId": job}]
    assert r1["audioUrl"].startswith("https://")

    # extract con Bedrock simulado: una cita real y una inventada.
    class FakeBedrock:
        def converse(self, **kw):
            assert kw["toolConfig"]["toolChoice"] == {"tool": {"name": "registrar_campos"}}
            assert kw["inferenceConfig"]["temperature"] == 0
            return {"stopReason": "tool_use", "output": {"message": {"content": [{"toolUse": {
                "name": "registrar_campos", "input": {"campos": [
                    {"campoId": "nombre_declarante", "valor": "Marta Lucía Rojas", "confianza": "alta",
                     "cita": "Me llamo Marta Lucía Rojas", "timestamp_segundos": 3},
                    {"campoId": "documento_identidad", "valor": "999", "confianza": "alta",
                     "cita": "mi cédula es 999", "timestamp_segundos": 5},
                ]}}}]}}}

    monkeypatch.setattr(ext, "_bedrock", lambda: FakeBedrock())
    assert ext.handler({"jobId": job}, None) == {"ok": True}

    caso = json.loads(gj.handler(_evento("GET", "/jobs/x", job), None)["body"])
    assert caso["estado"] == "LISTO" and len(caso["campos"]) == 9
    por_id = {c["campoId"]: c for c in caso["campos"]}
    assert por_id["nombre_declarante"]["estado"] == "propuesto"
    assert por_id["nombre_declarante"]["timestampSegundos"] == 3.0
    assert por_id["documento_identidad"]["estado"] == "sin_evidencia"
    assert por_id["documento_identidad"]["motivoDescarte"] == "cita_no_literal"
    # Invariante constitución III: todo valor lleva cita y segundo.
    assert all(c["cita"] and c["timestampSegundos"] is not None for c in caso["campos"] if c["valor"])

    # update_field: confirmar, editar, 409 si no está LISTO, 404 campo inexistente.
    def patch(campo, body):
        return uf.handler(_evento("PATCH", "/x", job, body, campoId=campo), None)

    assert json.loads(patch("nombre_declarante", {"accion": "confirmar"})["body"])["estado"] == "confirmado"
    r = json.loads(patch("observaciones", {"accion": "editar", "valor": "Nota manual"})["body"])
    assert r["estado"] == "editado" and r["cita"] is None
    assert patch("nada", {"accion": "confirmar"})["statusCode"] == 404
    assert patch("observaciones", {"accion": "editar"})["statusCode"] == 400
    persistido = {c["campoId"]: c for c in db.obtener(job)["campos"]}
    assert persistido["nombre_declarante"]["estado"] == "confirmado"
    assert persistido["observaciones"]["valor"] == "Nota manual"

    # export
    r = exp.handler(_evento("POST", "/x", job, {"formato": "pdf"}), None)
    cuerpo = json.loads(r["body"])
    assert r["statusCode"] == 200 and cuerpo["pendientes"] == {"sinConfirmar": 0, "sinEvidencia": 7}
    assert exp.handler(_evento("POST", "/x", job, {"formato": "xls"}), None)["statusCode"] == 400
    claves = [o["Key"] for o in aws.list_objects_v2(Bucket="actas-b")["Contents"]]
    assert len(claves) == 1 and claves[0].startswith(f"acta/{job}/")


def test_extract_fallido_deja_error_y_reintentar_requiere_transcripcion(aws, monkeypatch, transcribe_json):
    from extract import handler as ext
    from get_job import handler as gj

    job = str(uuid.uuid4())
    db.crear_caso(job, "declaracion-testigo", f"audio/{job}/a.mp3", "a.mp3")
    db.transicion(job, "SUBIDO", "TRANSCRIBIENDO", {"transcripcionKey": f"{job}.json"})
    db.transicion(job, "TRANSCRIBIENDO", "EXTRAYENDO")
    aws.put_object(Bucket="trans-b", Key=f"{job}.json", Body=json.dumps(transcribe_json).encode())

    class Roto:
        def converse(self, **kw):
            raise RuntimeError("throttled")

    monkeypatch.setattr(ext, "_bedrock", lambda: Roto())
    assert ext.handler({"jobId": job}, None) == {"ok": False}
    assert db.obtener(job)["estado"] == "ERROR"

    lanzadas = []
    monkeypatch.setattr(gj, "_lambda", lambda: type("L", (), {"invoke": lambda s, **kw: lanzadas.append(kw)})())
    r = gj.handler(_evento("POST", "/jobs/x/reintentar", job), None)
    assert r["statusCode"] == 202 and db.obtener(job)["estado"] == "EXTRAYENDO" and len(lanzadas) == 1
    # Ya no está en ERROR: otro reintento es 409.
    assert gj.handler(_evento("POST", "/jobs/x/reintentar", job), None)["statusCode"] == 409


def test_process_inicia_transcribe_una_vez(aws, monkeypatch):
    from process import handler as pr

    job = str(uuid.uuid4())
    db.crear_caso(job, "declaracion-testigo", f"audio/{job}/a.mp3", "a.mp3")
    llamadas = []

    class FakeTranscribe:
        def start_transcription_job(self, **kw):
            llamadas.append(kw)

    monkeypatch.setattr(pr, "_transcribe", lambda: FakeTranscribe())
    ev = {"Records": [{"s3": {"object": {"key": f"audio/{job}/a.mp3"}}}]}
    pr.handler(ev, None)
    pr.handler(ev, None)  # reintento del evento S3: se ignora, el caso ya no está SUBIDO
    assert len(llamadas) == 1
    k = llamadas[0]
    assert k["LanguageCode"] == "es-US" and k["TranscriptionJobName"] == job
    assert k["Settings"] == {"ShowSpeakerLabels": True, "MaxSpeakerLabels": 4}
    caso = db.obtener(job)
    assert caso["estado"] == "TRANSCRIBIENDO" and caso["transcripcionKey"] == f"{job}.json"


def test_extract_usa_api_de_anthropic_si_hay_key(monkeypatch):
    """Con ANTHROPIC_API_KEY se llama a la API directa con la herramienta forzada, no a Bedrock."""
    import io
    import json as _json
    from extract import handler as ext

    visto = {}

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def falso_urlopen(req, timeout=None):
        visto["url"] = req.full_url
        visto["key"] = req.headers.get("X-api-key")
        visto["cuerpo"] = _json.loads(req.data)
        salida = {"content": [{"type": "tool_use", "name": "registrar_campos", "input": {"campos": []}}]}
        return Resp(_json.dumps(salida).encode())

    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-prueba")
    monkeypatch.setattr(ext.urllib.request, "urlopen", falso_urlopen)
    monkeypatch.setattr(ext, "_bedrock", lambda: (_ for _ in ()).throw(AssertionError("no debe usar Bedrock")))

    assert ext._llamar_anthropic("hola") == {"campos": []}
    assert visto["url"] == "https://api.anthropic.com/v1/messages"
    assert visto["key"] == "sk-ant-prueba"
    assert visto["cuerpo"]["tool_choice"] == {"type": "tool", "name": "registrar_campos"}
    assert visto["cuerpo"]["tools"][0]["input_schema"]["type"] == "object"


def test_tope_diario_bloquea_casos_y_reintentos(aws, monkeypatch):
    from create_job import handler as h

    monkeypatch.setenv("MAX_CASOS_DIA", "2")
    ev = _evento("POST", "/jobs", body={
        "plantillaId": "declaracion-testigo", "nombreArchivo": "a.mp3", "contentType": "audio/mpeg"})
    assert [h.handler(ev, None)["statusCode"] for _ in range(3)] == [201, 201, 429]


def test_interruptor_demo_desactivada(aws, monkeypatch):
    from create_job import handler as h

    monkeypatch.setenv("DEMO_ACTIVA", "false")
    ev = _evento("POST", "/jobs", body={
        "plantillaId": "declaracion-testigo", "nombreArchivo": "a.mp3", "contentType": "audio/mpeg"})
    assert h.handler(ev, None)["statusCode"] == 503
