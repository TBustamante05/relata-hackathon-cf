"""Invocación asíncrona {jobId} — transcripción → Bedrock (tool use forzado) → validación de citas."""
import functools
import json
import logging
import os

import boto3

from common import db, evidence, prompts, templates, transcript

logger = logging.getLogger()
logger.setLevel(logging.INFO)

ERROR_GENERICO = "No se pudieron extraer los campos de la entrevista. Intente de nuevo."


@functools.lru_cache(maxsize=1)
def _s3():
    return boto3.client("s3")


@functools.lru_cache(maxsize=1)
def _bedrock():
    return boto3.client("bedrock-runtime")


def _extraer(caso: dict) -> list[dict]:
    plantilla = templates.obtener(caso["plantillaId"])
    if plantilla is None:
        raise ValueError(f"Plantilla inexistente: {caso['plantillaId']}")

    obj = _s3().get_object(Bucket=os.environ["TRANSCRIPTS_BUCKET"], Key=caso["transcripcionKey"])
    palabras = transcript.parsear(json.loads(obj["Body"].read()))
    texto = transcript.formatear(transcript.segmentos(palabras))

    resp = _bedrock().converse(
        modelId=os.environ["MODEL_ID"],
        system=[{"text": prompts.SISTEMA}],
        messages=[{"role": "user", "content": [{"text": prompts.mensaje_usuario(plantilla, texto)}]}],
        inferenceConfig={"temperature": 0, "maxTokens": 4096},
        toolConfig=prompts.tool_config(),
    )
    entrada = None
    for bloque in resp["output"]["message"]["content"]:
        uso = bloque.get("toolUse")
        if uso and uso.get("name") == prompts.TOOL_NAME:
            entrada = uso["input"]
            break
    if entrada is None or not isinstance(entrada.get("campos"), list):
        raise ValueError(f"El modelo no devolvió la herramienta esperada (stopReason={resp.get('stopReason')})")
    return evidence.procesar(entrada["campos"], plantilla, palabras)


def handler(event, context):
    job_id = event["jobId"]
    caso = db.obtener(job_id)
    if not caso or caso["estado"] != "EXTRAYENDO" or not caso.get("transcripcionKey"):
        logger.info("Caso %s no está listo para extraer; se ignora", job_id)
        return {"ok": False}
    try:
        campos = _extraer(caso)
    except Exception:  # noqa: BLE001
        logger.exception("Falló la extracción de %s", job_id)
        db.transicion(job_id, "EXTRAYENDO", "ERROR", {"error": ERROR_GENERICO})
        return {"ok": False}
    db.transicion(job_id, "EXTRAYENDO", "LISTO", {"campos": campos}, remover=["error"])
    return {"ok": True}
