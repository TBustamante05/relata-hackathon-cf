"""POST /jobs/{jobId}/exportar — genera el acta en Word o PDF y devuelve una URL de descarga."""
import functools
import os
import time

import boto3
from botocore.config import Config

from common import db, http, templates
from export import render

FORMATOS = {
    "docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", render.generar_docx),
    "pdf": ("application/pdf", render.generar_pdf),
}


@functools.lru_cache(maxsize=1)
def _s3():
    return boto3.client("s3", config=Config(signature_version="s3v4"))


@http.api
def handler(event, context):
    job_id = http.job_id(event)
    body = http.cuerpo_json(event)
    formato = body.get("formato")
    if formato not in FORMATOS:
        raise http.HttpError(400, "El formato debe ser docx (Word) o pdf.")
    incluir = body.get("incluirSinConfirmar", False)
    if not isinstance(incluir, bool):
        raise http.HttpError(400, "`incluirSinConfirmar` debe ser verdadero o falso.")

    caso = db.obtener(job_id)
    if not caso:
        raise http.HttpError(404, "No se encontró la entrevista solicitada.")
    if caso["estado"] != "LISTO":
        raise http.HttpError(409, "El acta solo se puede exportar cuando el procesamiento ha terminado.")
    plantilla = templates.obtener(caso["plantillaId"])
    if plantilla is None:
        raise http.HttpError(409, "La plantilla de esta entrevista ya no está disponible.")

    campos = caso.get("campos", [])
    content_type, generar = FORMATOS[formato]
    contenido = generar(plantilla, campos, incluir)

    key = f"acta/{job_id}/{int(time.time())}.{formato}"
    bucket = os.environ["ACTAS_BUCKET"]
    _s3().put_object(Bucket=bucket, Key=key, Body=contenido, ContentType=content_type)
    url = _s3().generate_presigned_url(
        "get_object",
        Params={
            "Bucket": bucket,
            "Key": key,
            "ResponseContentDisposition": f'attachment; filename="acta-{plantilla["id"]}.{formato}"',
        },
        ExpiresIn=3600,
    )
    return http.respuesta(200, {"url": url, "pendientes": render.pendientes(campos)})
