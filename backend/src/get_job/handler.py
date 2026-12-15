"""GET /jobs/{jobId} y POST /jobs/{jobId}/reintentar.

`get_job` decide cuándo extraer: al completarse Transcribe hace un update condicional
TRANSCRIBIENDO→EXTRAYENDO (un solo ganador) y lanza `extract` de forma asíncrona.
"""
import functools
import json
import logging
import os

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from common import db, http

logger = logging.getLogger()
logger.setLevel(logging.INFO)

ERR_TRANSCRIPCION = "No se pudo transcribir el audio. Suba el archivo de nuevo."
ERR_LANZAR = "No se pudo iniciar la extracción de los campos. Intente de nuevo."


@functools.lru_cache(maxsize=1)
def _transcribe():
    return boto3.client("transcribe")


@functools.lru_cache(maxsize=1)
def _lambda():
    return boto3.client("lambda")


@functools.lru_cache(maxsize=1)
def _s3():
    return boto3.client("s3", config=Config(signature_version="s3v4"))


def _lanzar_extract(job_id: str) -> bool:
    """Invoca `extract` en segundo plano. Si falla, deja el caso en ERROR (reintentable)."""
    try:
        _lambda().invoke(
            FunctionName=os.environ["EXTRACT_FUNCTION_NAME"],
            InvocationType="Event",
            Payload=json.dumps({"jobId": job_id}).encode(),
        )
        return True
    except ClientError:
        logger.exception("No se pudo invocar extract para %s", job_id)
        db.transicion(job_id, "EXTRAYENDO", "ERROR", {"error": ERR_LANZAR})
        return False


def _avanzar_transcripcion(caso: dict) -> None:
    try:
        estado = _transcribe().get_transcription_job(TranscriptionJobName=caso["jobId"])[
            "TranscriptionJob"
        ]["TranscriptionJobStatus"]
    except ClientError:
        logger.exception("No se pudo consultar Transcribe para %s", caso["jobId"])
        return
    if estado == "COMPLETED":
        if db.transicion(caso["jobId"], "TRANSCRIBIENDO", "EXTRAYENDO"):
            _lanzar_extract(caso["jobId"])
    elif estado == "FAILED":
        db.transicion(
            caso["jobId"], "TRANSCRIBIENDO", "ERROR", {"error": ERR_TRANSCRIPCION}, remover=["transcripcionKey"]
        )


def _obtener(job_id: str) -> dict:
    caso = db.obtener(job_id)
    if not caso:
        raise http.HttpError(404, "No se encontró la entrevista solicitada.")
    if caso["estado"] == "TRANSCRIBIENDO":
        _avanzar_transcripcion(caso)
        caso = db.obtener(job_id) or caso

    salida = {
        "jobId": caso["jobId"],
        "estado": caso["estado"],
        "plantillaId": caso["plantillaId"],
        "nombreArchivo": caso.get("nombreArchivo"),
        "audioUrl": _s3().generate_presigned_url(
            "get_object",
            Params={"Bucket": os.environ["AUDIO_BUCKET"], "Key": caso["audioKey"]},
            ExpiresIn=3600,
        ),
    }
    if caso["estado"] == "LISTO":
        salida["campos"] = caso.get("campos", [])
    if caso["estado"] == "ERROR":
        salida["error"] = caso.get("error")
        salida["puedeReintentar"] = bool(caso.get("transcripcionKey"))
    return salida


def _reintentar(job_id: str) -> dict:
    caso = db.obtener(job_id)
    if not caso:
        raise http.HttpError(404, "No se encontró la entrevista solicitada.")
    if caso["estado"] != "ERROR" or not caso.get("transcripcionKey"):
        raise http.HttpError(
            409, "Solo se puede reintentar una entrevista con error que ya tenga su transcripción. Suba el audio de nuevo."
        )
    if not db.consumir_cupo(int(os.environ.get("MAX_CASOS_DIA", "30"))):
        raise http.HttpError(429, "Se alcanzó el límite diario de la demostración. Intente de nuevo mañana.")
    if not db.transicion(job_id, "ERROR", "EXTRAYENDO", remover=["error"]):
        raise http.HttpError(409, "La entrevista ya se está procesando.")
    _lanzar_extract(job_id)
    return {"jobId": job_id, "estado": "EXTRAYENDO"}


@http.api
def handler(event, context):
    job_id = http.job_id(event)
    ruta = (event.get("requestContext") or {}).get("http", {}).get("method", "GET")
    if ruta == "POST":
        return http.respuesta(202, _reintentar(job_id))
    return http.respuesta(200, _obtener(job_id))
