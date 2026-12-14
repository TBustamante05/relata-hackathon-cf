"""Convierte el JSON de Amazon Transcribe en palabras con tiempo y segmentos por hablante."""

PAUSA_SEGUNDOS = 1.5


def parsear(js: dict) -> list[dict]:
    """Devuelve la lista de palabras `{texto, inicio, fin, hablante}` en orden.

    La puntuación se pega a la palabra anterior. El hablante se toma de
    `results.speaker_labels` (cruzado por `start_time`).
    """
    res = (js or {}).get("results") or {}
    hablantes = {}
    for seg in (res.get("speaker_labels") or {}).get("segments", []):
        for it in seg.get("items", []):
            hablantes[it.get("start_time")] = it.get("speaker_label")

    palabras: list[dict] = []
    for it in res.get("items", []):
        contenido = (it.get("alternatives") or [{}])[0].get("content", "")
        if it.get("type") == "punctuation":
            if palabras:
                palabras[-1]["texto"] += contenido
            continue
        if "start_time" not in it or "end_time" not in it or not contenido:
            continue
        hablante = hablantes.get(it["start_time"]) or it.get("speaker_label")
        if hablante is None and palabras:
            hablante = palabras[-1]["hablante"]
        palabras.append(
            {
                "texto": contenido,
                "inicio": float(it["start_time"]),
                "fin": float(it["end_time"]),
                "hablante": hablante,
            }
        )
    if not palabras:
        raise ValueError("La transcripción no contiene texto")
    return palabras


def segmentos(palabras: list[dict]) -> list[dict]:
    """Une palabras por hablante; corta cuando cambia el hablante o hay pausa > 1.5 s."""
    salida: list[dict] = []
    actual = None
    for p in palabras:
        if (
            actual is None
            or p["hablante"] != actual["hablante"]
            or p["inicio"] - actual["fin"] > PAUSA_SEGUNDOS
        ):
            actual = {
                "inicio": p["inicio"],
                "fin": p["fin"],
                "hablante": p["hablante"],
                "texto": p["texto"],
            }
            salida.append(actual)
        else:
            actual["texto"] += " " + p["texto"]
            actual["fin"] = p["fin"]
    return salida


def _mmss(segundos: float) -> str:
    s = int(segundos)
    return f"{s // 60:02d}:{s % 60:02d}"


def _nombre_hablante(etiqueta) -> str:
    if isinstance(etiqueta, str) and etiqueta.startswith("spk_"):
        try:
            return f"Hablante {int(etiqueta[4:]) + 1}"
        except ValueError:
            pass
    return "Hablante"


def formatear(segs: list[dict]) -> str:
    """Texto para el modelo: una línea `[mm:ss | Hablante N] texto` por segmento."""
    return "\n".join(
        f"[{_mmss(s['inicio'])} | {_nombre_hablante(s['hablante'])}] {s['texto']}" for s in segs
    )
