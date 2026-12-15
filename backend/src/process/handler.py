"""Evento S3 (audio/<jobId>/<archivo>) — inicia Amazon Transcribe y marca TRANSCRIBIENDO."""
import functools
import logging
import os
import re
import urllib.parse

import boto3
from botocore.exceptions import ClientError

from common import db

logger = logging.getLogger()
logger.setLevel(logging.INFO)
_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


@functools.lru_cache(maxsize=1)
def _transcribe():
    return boto3.client("transcribe")


def handler(event, context):
    for rec in event.get("Records", []):
        key = urllib.parse.unquote_plus(rec["s3"]["object"]["key"])
        partes = key.split("/")
        if len(partes) < 3 or partes[0] != "audio" or not _UUID.match(partes[1]):
            logger.warning("Clave ignorada: %s", key)
            continue
        job_id = partes[1]

        caso = db.obtener(job_id)
        if not caso or caso["estado"] != "SUBIDO":
            logger.info("Caso %s ausente o ya procesado; se ignora el evento", job_id)
            continue

        try:
            _transcribe().start_transcription_job(
                TranscriptionJobName=job_id,
                LanguageCode=os.environ.get("TRANSCRIBE_LANGUAGE_CODE", "es-US"),
                Media={"MediaFileUri": f"s3://{os.environ['AUDIO_BUCKET']}/{key}"},
                OutputBucketName=os.environ["TRANSCRIPTS_BUCKET"],
                OutputKey=f"{job_id}.json",
                Settings={"ShowSpeakerLabels": True, "MaxSpeakerLabels": 4},
            )
        except ClientError as e:
            if e.response["Error"]["Code"] != "ConflictException":
                logger.exception("No se pudo iniciar la transcripción de %s", job_id)
                db.transicion(
                    job_id,
                    "SUBIDO",
                    "ERROR",
                    {"error": "No se pudo iniciar la transcripción del audio. Suba el archivo de nuevo."},
                )
                continue
            # ConflictException: el evento de S3 se reintentó y el trabajo ya existe.

        db.transicion(job_id, "SUBIDO", "TRANSCRIBIENDO", {"transcripcionKey": f"{job_id}.json"})
    return {"ok": True}
