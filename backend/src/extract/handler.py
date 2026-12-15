"""Invocación asíncrona {jobId} — transcripción → Bedrock (tool use forzado) → validación de citas."""
import functools
import json
import logging
import os
import urllib.error
import urllib.request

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


def _llamar_bedrock(mensaje: str) -> dict | None:
    resp = _bedrock().converse(
        modelId=os.environ["MODEL_ID"],
        system=[{"text": prompts.SISTEMA}],
        messages=[{"role": "user", "content": [{"text": mensaje}]}],
        inferenceConfig={"temperature": 0, "maxTokens": 4096},
        toolConfig=prompts.tool_config(),
    )
    for bloque in resp["output"]["message"]["content"]:
        uso = bloque.get("toolUse")
        if uso and uso.get("name") == prompts.TOOL_NAME:
            return uso["input"]
    return None


def _llamar_anthropic(mensaje: str) -> dict | None:
    """API directa de Anthropic (alternativa cuando Bedrock no está habilitado). Misma herramienta forzada."""
    spec = prompts.herramienta()["toolSpec"]
    cuerpo = {
        "model": os.environ.get("ANTHROPIC_MODEL_ID", "claude-haiku-5-5"),
        "max_tokens": 4096,
        "temperature": 0,
        "system": prompts.SISTEMA,
        "messages": [{"role": "user", "content": mensaje}],
        "tools": [{"name": spec["name"], "description": spec["description"], "input_schema": spec["inputSchema"]["json"]}],
        "tool_choice": {"type": "tool", "name": prompts.TOOL_NAME},
    }
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(cuerpo).encode(),
        headers={
            "content-type": "application/json",
            "x-api-key": os.environ["ANTHROPIC_API_KEY"],
            "anthropic-version": "2023-06-01",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=100) as r:  # noqa: S310 - URL fija https
            resp = json.loads(r.read())
    except urllib.error.HTTPError as e:
        # Sin cuerpo completo en el log: solo estado y tipo de error (nunca la key).
        raise RuntimeError(f"Anthropic API HTTP {e.code}: {e.read()[:300]!r}") from None
    for bloque in resp.get("content", []):
        if bloque.get("type") == "tool_use" and bloque.get("name") == prompts.TOOL_NAME:
            return bloque["input"]
    return None


def _extraer(caso: dict) -> list[dict]:
    plantilla = templates.obtener(caso["plantillaId"])
    if plantilla is None:
        raise ValueError(f"Plantilla inexistente: {caso['plantillaId']}")

    obj = _s3().get_object(Bucket=os.environ["TRANSCRIPTS_BUCKET"], Key=caso["transcripcionKey"])
    palabras = transcript.parsear(json.loads(obj["Body"].read()))
    texto = transcript.formatear(transcript.segmentos(palabras))

    mensaje = prompts.mensaje_usuario(plantilla, texto)
    if os.environ.get("ANTHROPIC_API_KEY"):
        entrada = _llamar_anthropic(mensaje)
    else:
        entrada = _llamar_bedrock(mensaje)
    if entrada is None or not isinstance(entrada.get("campos"), list):
        raise ValueError("El modelo no devolvió la herramienta esperada")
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
