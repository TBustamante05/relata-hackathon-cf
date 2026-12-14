"""Respuestas HTTP JSON, errores en español y CORS para las Lambdas de la API."""
import base64
import functools
import json
import logging
import re
from decimal import Decimal

logger = logging.getLogger()
logger.setLevel(logging.INFO)

CORS = {"Access-Control-Allow-Origin": "*"}
_UUID = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE
)


class HttpError(Exception):
    def __init__(self, status: int, mensaje: str):
        super().__init__(mensaje)
        self.status = status
        self.mensaje = mensaje


def _default(o):
    if isinstance(o, Decimal):
        return int(o) if o == o.to_integral_value() else float(o)
    raise TypeError(f"No serializable: {type(o)}")


def respuesta(status: int, cuerpo) -> dict:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json; charset=utf-8", **CORS},
        "body": json.dumps(cuerpo, default=_default, ensure_ascii=False),
    }


def error(status: int, mensaje: str) -> dict:
    return respuesta(status, {"mensaje": mensaje})


def cuerpo_json(event: dict) -> dict:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded") and raw:
        raw = base64.b64decode(raw).decode("utf-8", errors="replace")
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except ValueError:
        raise HttpError(400, "El cuerpo de la solicitud no es un JSON válido.")
    if not isinstance(data, dict):
        raise HttpError(400, "El cuerpo de la solicitud debe ser un objeto JSON.")
    return data


def job_id(event: dict) -> str:
    valor = (event.get("pathParameters") or {}).get("jobId", "")
    if not _UUID.match(valor):
        raise HttpError(404, "No se encontró la entrevista solicitada.")
    return valor.lower()


def api(fn):
    """Decorador: convierte HttpError y errores inesperados en respuestas JSON en español."""

    @functools.wraps(fn)
    def wrapper(event, context):
        try:
            return fn(event, context)
        except HttpError as e:
            return error(e.status, e.mensaje)
        except Exception:  # noqa: BLE001
            logger.exception("Error inesperado")
            return error(500, "Ocurrió un error inesperado. Intente de nuevo en unos momentos.")

    return wrapper
