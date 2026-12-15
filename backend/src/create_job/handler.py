"""POST /jobs — crea el caso y devuelve el POST prefirmado para subir el audio a S3."""
import functools
import os
import re
import uuid

import boto3
from botocore.config import Config

from common import db, http, templates

MAX_BYTES = 10 * 1024 * 1024
EXTENSIONES = {"mp3", "wav", "m4a", "mp4", "ogg", "flac", "webm", "amr"}
MAX_NOMBRE = 200


@functools.lru_cache(maxsize=1)
def _s3():
    return boto3.client("s3", config=Config(signature_version="s3v4"))


def _nombre_seguro(nombre: str) -> str:
    """Conserva solo caracteres seguros para la clave S3 / URI de Transcribe."""
    return re.sub(r"[^A-Za-z0-9._-]+", "_", nombre).strip("._") or "audio"


@http.api
def handler(event, context):
    if os.environ.get("DEMO_ACTIVA", "true").lower() != "true":
        raise http.HttpError(503, "La demostración está temporalmente desactivada.")
    body = http.cuerpo_json(event)
    plantilla_id = body.get("plantillaId")
    nombre = body.get("nombreArchivo")
    content_type = body.get("contentType")

    if not isinstance(plantilla_id, str) or templates.obtener(plantilla_id) is None:
        raise http.HttpError(400, "La plantilla seleccionada no existe.")
    if not isinstance(nombre, str) or not nombre.strip() or len(nombre) > MAX_NOMBRE:
        raise http.HttpError(400, f"El nombre del archivo es obligatorio y debe tener máximo {MAX_NOMBRE} caracteres.")
    extension = nombre.rsplit(".", 1)[-1].lower() if "." in nombre else ""
    if not isinstance(content_type, str) or not content_type.lower().startswith("audio/") or extension not in EXTENSIONES:
        raise http.HttpError(
            400, "El archivo debe ser de audio (MP3, WAV, M4A, OGG o FLAC). Seleccione otro archivo."
        )

    if not db.consumir_cupo(int(os.environ.get("MAX_CASOS_DIA", "30"))):
        raise http.HttpError(429, "Se alcanzó el límite diario de la demostración. Intente de nuevo mañana.")

    job_id = str(uuid.uuid4())
    key = f"audio/{job_id}/{_nombre_seguro(nombre)}"
    post = _s3().generate_presigned_post(
        Bucket=os.environ["AUDIO_BUCKET"],
        Key=key,
        Fields={"Content-Type": content_type},
        Conditions=[
            ["content-length-range", 1, MAX_BYTES],
            ["eq", "$Content-Type", content_type],
        ],
        ExpiresIn=900,
    )
    db.crear_caso(job_id, plantilla_id, key, nombre.strip())
    return http.respuesta(201, {"jobId": job_id, "upload": {"url": post["url"], "fields": post["fields"]}})
