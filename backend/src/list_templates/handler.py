"""GET /plantillas — lista las plantillas disponibles."""
from common import http, templates


@http.api
def handler(event, context):
    return http.respuesta(200, templates.listar())
