"""Carga y validación de plantillas JSON (contracts/plantilla.schema.json)."""
import json
import re
from pathlib import Path

DIRECTORIO = Path(__file__).resolve().parent.parent / "templates"
TIPOS = {"texto", "fecha", "numero", "si_no", "lista"}
_SLUG = re.compile(r"^[a-z0-9-]+$")
_SLUG_CAMPO = re.compile(r"^[a-z0-9_]+$")


def validar(p: dict) -> dict:
    """Valida una plantilla según el esquema del contrato. Lanza ValueError si es inválida."""
    if not isinstance(p, dict):
        raise ValueError("La plantilla debe ser un objeto")
    extra = set(p) - {"id", "nombre", "descripcion", "campos"}
    if extra:
        raise ValueError(f"Propiedades no permitidas en la plantilla: {sorted(extra)}")
    if not isinstance(p.get("id"), str) or not _SLUG.match(p["id"]):
        raise ValueError("`id` de plantilla inválido")
    if not isinstance(p.get("nombre"), str) or not p["nombre"]:
        raise ValueError("`nombre` de plantilla requerido")
    campos = p.get("campos")
    if not isinstance(campos, list) or not campos:
        raise ValueError("La plantilla necesita al menos un campo")
    vistos = set()
    for c in campos:
        if not isinstance(c, dict):
            raise ValueError("Cada campo debe ser un objeto")
        extra = set(c) - {"id", "etiqueta", "pregunta", "tipo", "requerido"}
        if extra:
            raise ValueError(f"Propiedades no permitidas en el campo: {sorted(extra)}")
        if not isinstance(c.get("id"), str) or not _SLUG_CAMPO.match(c["id"]):
            raise ValueError(f"`id` de campo inválido: {c.get('id')!r}")
        if c["id"] in vistos:
            raise ValueError(f"Campo duplicado: {c['id']}")
        vistos.add(c["id"])
        for k in ("etiqueta", "pregunta"):
            if not isinstance(c.get(k), str) or not c[k]:
                raise ValueError(f"`{k}` requerido en el campo {c['id']}")
        if c.get("tipo") not in TIPOS:
            raise ValueError(f"`tipo` inválido en el campo {c['id']}")
        if "requerido" in c and not isinstance(c["requerido"], bool):
            raise ValueError(f"`requerido` debe ser booleano en {c['id']}")
    return p


def listar() -> list[dict]:
    plantillas = []
    for ruta in sorted(DIRECTORIO.glob("*.json")):
        plantillas.append(validar(json.loads(ruta.read_text(encoding="utf-8"))))
    return plantillas


def obtener(plantilla_id: str):
    for p in listar():
        if p["id"] == plantilla_id:
            return p
    return None
