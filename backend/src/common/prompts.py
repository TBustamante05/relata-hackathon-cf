"""Prompt de sistema (español de Colombia) y herramienta `registrar_campos` para Bedrock."""
import json
from pathlib import Path

# Copia de specs/001-audio-to-template/contracts/extraction-tool.json (un test verifica que coincidan).
_RUTA_TOOL = Path(__file__).resolve().parent / "extraction_tool.json"
TOOL_NAME = "registrar_campos"

SISTEMA = """Eres un asistente que ayuda a investigadores de casos de reclamación de pensiones en Colombia \
a diligenciar actas a partir de la transcripción de una entrevista.

Reglas obligatorias:
1. Usa únicamente información que aparezca en la transcripción. No inventes, no supongas, no completes con \
conocimiento externo.
2. Para cada campo con valor, `cita` debe ser un fragmento COPIADO TEXTUALMENTE de la transcripción, tal como \
aparece, sin parafrasear, sin corregir ortografía y sin incluir el prefijo `[mm:ss | Hablante N]`. Usa un \
fragmento corto pero suficiente que sustente el valor.
3. `timestamp_segundos` es el segundo de inicio (convertido de mm:ss) del segmento donde aparece la cita.
4. Si la entrevista no contiene información para un campo, devuelve `valor`, `confianza`, `cita` y \
`timestamp_segundos` en null. Es preferible dejar un campo vacío que adivinarlo.
5. Calibra `confianza`: "alta" si se dijo de forma explícita y clara; "media" si es inferido o hay una \
ambigüedad leve; "baja" si es dudoso, contradictorio o el audio es poco claro.
6. Si el mismo dato aparece con valores distintos, elige el mejor sustentado y baja la confianza a "media" \
o "baja".
7. Escribe los valores en español. Fechas como DD/MM/AAAA cuando estén completas; si la fecha es parcial, \
escríbela como se dijo y usa confianza "media". Campos sí/no: "Sí" o "No". Campos lista: elementos separados \
por "; ".
8. Devuelve exactamente un elemento por cada campo de la plantilla, usando su `campoId`. Responde \
únicamente llamando a la herramienta `registrar_campos`."""


def herramienta() -> dict:
    return json.loads(_RUTA_TOOL.read_text(encoding="utf-8"))


def tool_config() -> dict:
    return {"tools": [herramienta()], "toolChoice": {"tool": {"name": TOOL_NAME}}}


def mensaje_usuario(plantilla: dict, transcripcion: str) -> str:
    lineas = [f"Plantilla: {plantilla['nombre']}", "", "Campos a extraer:"]
    for c in plantilla["campos"]:
        lineas.append(f"- campoId: {c['id']} | {c['etiqueta']} | tipo: {c['tipo']} | buscar: {c['pregunta']}")
    lineas += ["", "Transcripción de la entrevista (un segmento por línea, con su segundo de inicio):", "", transcripcion]
    return "\n".join(lineas)
