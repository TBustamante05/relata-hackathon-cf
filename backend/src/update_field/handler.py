"""PATCH /jobs/{jobId}/campos/{campoId} — el investigador confirma, edita o rechaza un campo."""
from common import db, http

MAX_VALOR = 2000
ACCIONES = {"confirmar", "editar", "rechazar"}


def aplicar_accion(campo: dict, accion: str, valor=None) -> dict:
    """Devuelve el campo actualizado según data-model.md. Lanza HttpError si no procede."""
    if accion not in ACCIONES:
        raise http.HttpError(400, "La acción debe ser confirmar, editar o rechazar.")
    nuevo = dict(campo)

    if accion == "editar":
        if not isinstance(valor, str) or not valor.strip():
            raise http.HttpError(400, "Para editar un campo debe indicar el nuevo valor.")
        if len(valor) > MAX_VALOR:
            raise http.HttpError(400, f"El valor no puede superar los {MAX_VALOR} caracteres.")
        # Se conservan valorOriginal y cita originales; no se toca el segundo ni el hablante.
        nuevo["valor"] = valor.strip()
        nuevo["estado"] = "editado"
        return nuevo

    if campo["estado"] == "sin_evidencia":
        raise http.HttpError(
            409, "Este campo no tiene valor ni evidencia. Edítelo para ingresar el valor manualmente."
        )
    if accion == "rechazar":
        nuevo["estado"] = "rechazado"
    elif campo["estado"] != "editado":  # confirmar un campo ya editado conserva "editado"
        nuevo["estado"] = "confirmado"
    return nuevo


@http.api
def handler(event, context):
    job_id = http.job_id(event)
    campo_id = (event.get("pathParameters") or {}).get("campoId", "")
    body = http.cuerpo_json(event)

    caso = db.obtener(job_id)
    if not caso:
        raise http.HttpError(404, "No se encontró la entrevista solicitada.")
    if caso["estado"] != "LISTO":
        raise http.HttpError(409, "Solo se pueden revisar los campos cuando el procesamiento ha terminado.")

    campos = caso.get("campos", [])
    indice = next((i for i, c in enumerate(campos) if c["campoId"] == campo_id), None)
    if indice is None:
        raise http.HttpError(404, "El campo indicado no existe en esta entrevista.")

    nuevo = aplicar_accion(campos[indice], body.get("accion"), body.get("valor"))
    if not db.actualizar_campo(job_id, indice, campo_id, nuevo):
        raise http.HttpError(409, "La entrevista cambió mientras se guardaba. Recargue e intente de nuevo.")
    return http.respuesta(200, nuevo)
