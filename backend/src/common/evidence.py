"""Validación de evidencia (constitución III): toda cita debe existir literalmente en la
transcripción; el segundo y el hablante se derivan de la transcripción, nunca del modelo."""
import re
import unicodedata

_PREFIJO_SEGMENTO = re.compile(r"\[\s*\d{1,2}:\d{2}(?::\d{2})?\s*\|[^\]]*\]")
CONFIANZAS = {"alta", "media", "baja"}


def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes ni puntuación, espacios colapsados."""
    t = unicodedata.normalize("NFD", (texto or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^0-9a-z]+", " ", t).strip()


def limpiar_cita(cita: str) -> str:
    """Quita los prefijos `[mm:ss | Hablante N]` que el modelo pudo copiar del texto de entrada."""
    return re.sub(r"\s+", " ", _PREFIJO_SEGMENTO.sub(" ", cita or "")).strip()


def _tokens_transcripcion(palabras: list[dict]) -> list[tuple[str, int]]:
    tokens = []
    for idx, p in enumerate(palabras):
        for tok in normalizar(p["texto"]).split():
            tokens.append((tok, idx))
    return tokens


def localizar(cita: str, palabras: list[dict]):
    """Índice de la palabra donde empieza `cita` en la transcripción, o None si no es literal."""
    buscados = normalizar(limpiar_cita(cita)).split()
    if not buscados:
        return None
    tokens = _tokens_transcripcion(palabras)
    textos = [t for t, _ in tokens]
    n = len(buscados)
    for i in range(len(textos) - n + 1):
        if textos[i] == buscados[0] and textos[i : i + n] == buscados:
            return tokens[i][1]
    return None


def _vacio(campo_id: str, motivo: str | None) -> dict:
    return {
        "campoId": campo_id,
        "valor": None,
        "confianza": None,
        "cita": None,
        "timestampSegundos": None,
        "hablante": None,
        "estado": "sin_evidencia",
        "valorOriginal": None,
        "motivoDescarte": motivo,
    }


def _texto(v) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def procesar(propuestos: list[dict], plantilla: dict, palabras: list[dict]) -> list[dict]:
    """Devuelve exactamente un CampoExtraido por campo de la plantilla, en su orden.

    Ignora campos desconocidos, completa los faltantes como `sin_evidencia` y descarta
    (sin_evidencia) todo valor sin cita o con cita que no sea literal.
    """
    por_id = {}
    for c in propuestos or []:
        if isinstance(c, dict) and isinstance(c.get("campoId"), str):
            por_id.setdefault(c["campoId"], c)

    resultado = []
    for campo in plantilla["campos"]:
        cid = campo["id"]
        crudo = por_id.get(cid)
        if crudo is None:
            resultado.append(_vacio(cid, "campo_omitido"))
            continue
        valor = _texto(crudo.get("valor"))
        if valor is None:
            resultado.append(_vacio(cid, None))
            continue
        cita = limpiar_cita(_texto(crudo.get("cita")) or "")
        if not cita:
            resultado.append(_vacio(cid, "sin_cita"))
            continue
        idx = localizar(cita, palabras)
        if idx is None:
            resultado.append(_vacio(cid, "cita_no_literal"))
            continue
        confianza = crudo.get("confianza")
        resultado.append(
            {
                "campoId": cid,
                "valor": valor,
                "confianza": confianza if confianza in CONFIANZAS else "baja",
                "cita": cita,
                "timestampSegundos": palabras[idx]["inicio"],
                "hablante": palabras[idx]["hablante"],
                "estado": "propuesto",
                "valorOriginal": valor,
                "motivoDescarte": None,
            }
        )
    return resultado
