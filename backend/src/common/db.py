"""Acceso a DynamoDB (tabla `casos`) y transiciones de estado condicionales."""
import functools
import os
import time
from datetime import datetime, timezone
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError

TTL_SEGUNDOS = 7 * 24 * 3600

# Transiciones permitidas de Caso.estado (data-model.md y research R5).
TRANSICIONES = {
    ("SUBIDO", "TRANSCRIBIENDO"),
    ("SUBIDO", "ERROR"),
    ("TRANSCRIBIENDO", "TRANSCRITO"),
    ("TRANSCRIBIENDO", "EXTRAYENDO"),
    ("TRANSCRIBIENDO", "ERROR"),
    ("TRANSCRITO", "EXTRAYENDO"),
    ("TRANSCRITO", "ERROR"),
    ("EXTRAYENDO", "LISTO"),
    ("EXTRAYENDO", "ERROR"),
    ("ERROR", "EXTRAYENDO"),
}


@functools.lru_cache(maxsize=1)
def _tabla():
    return boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def reset_cache():
    _tabla.cache_clear()


def ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def a_ddb(valor):
    """DynamoDB no acepta float: los convierte a Decimal de forma recursiva."""
    if isinstance(valor, float):
        return Decimal(str(valor))
    if isinstance(valor, dict):
        return {k: a_ddb(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [a_ddb(v) for v in valor]
    return valor


def crear_caso(job_id: str, plantilla_id: str, audio_key: str, nombre_archivo: str) -> dict:
    ts = ahora()
    item = {
        "jobId": job_id,
        "estado": "SUBIDO",
        "plantillaId": plantilla_id,
        "audioKey": audio_key,
        "nombreArchivo": nombre_archivo,
        "creadoEn": ts,
        "actualizadoEn": ts,
        "expiraEn": int(time.time()) + TTL_SEGUNDOS,
    }
    _tabla().put_item(Item=item, ConditionExpression="attribute_not_exists(jobId)")
    return item


def consumir_cupo(limite: int) -> bool:
    """Tope diario (UTC) de usos de IA/Transcribe. Contador atómico; False si ya se alcanzó `limite`."""
    clave = "CUPO#" + datetime.now(timezone.utc).strftime("%Y-%m-%d")
    try:
        _tabla().update_item(
            Key={"jobId": clave},
            UpdateExpression="ADD usos :uno SET expiraEn = :ttl",
            ConditionExpression="attribute_not_exists(usos) OR usos < :lim",
            ExpressionAttributeValues={":uno": 1, ":lim": int(limite), ":ttl": int(time.time()) + 2 * 24 * 3600},
        )
        return True
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise


def obtener(job_id: str):
    return _tabla().get_item(Key={"jobId": job_id}).get("Item")


def transicion(job_id: str, desde, hacia: str, asignar: dict | None = None, remover=()) -> bool:
    """Cambia `estado` solo si el actual está en `desde` (un único ganador). True si lo logró."""
    desde = [desde] if isinstance(desde, str) else list(desde)
    for d in desde:
        if (d, hacia) not in TRANSICIONES:
            raise ValueError(f"Transición no permitida: {d} → {hacia}")

    valores_set = {"estado": hacia, "actualizadoEn": ahora(), **(asignar or {})}
    names, values, sets = {"#cest": "estado"}, {}, []
    for i, (k, v) in enumerate(valores_set.items()):
        names[f"#a{i}"] = k
        values[f":a{i}"] = a_ddb(v)
        sets.append(f"#a{i} = :a{i}")
    expr = "SET " + ", ".join(sets)
    if remover:
        quitar = []
        for i, k in enumerate(remover):
            names[f"#r{i}"] = k
            quitar.append(f"#r{i}")
        expr += " REMOVE " + ", ".join(quitar)
    marcas = []
    for i, d in enumerate(desde):
        values[f":d{i}"] = d
        marcas.append(f":d{i}")

    try:
        _tabla().update_item(
            Key={"jobId": job_id},
            UpdateExpression=expr,
            ConditionExpression=f"#cest IN ({', '.join(marcas)})",
            ExpressionAttributeNames=names,
            ExpressionAttributeValues=values,
        )
        return True
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise


def actualizar_campo(job_id: str, indice: int, campo_id: str, campo: dict) -> bool:
    """Reemplaza campos[indice] solo si el caso sigue LISTO y ese índice sigue siendo `campo_id`."""
    try:
        _tabla().update_item(
            Key={"jobId": job_id},
            UpdateExpression=f"SET #c[{int(indice)}] = :campo, #t = :ts",
            ConditionExpression=f"#e = :listo AND #c[{int(indice)}].campoId = :cid",
            ExpressionAttributeNames={"#c": "campos", "#e": "estado", "#t": "actualizadoEn"},
            ExpressionAttributeValues={
                ":campo": a_ddb(campo),
                ":ts": ahora(),
                ":listo": "LISTO",
                ":cid": campo_id,
            },
        )
        return True
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise
