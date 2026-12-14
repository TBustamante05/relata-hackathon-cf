"""Genera audio sintético de la entrevista de demostración con Amazon Polly.

Uso:  python samples/make_synthetic_audio.py   (credenciales AWS por perfil/entorno, us-east-1)
Escribe samples/entrevista-demo.mp3 (NO se versiona: está en .gitignore).
Polly no ofrece es-CO; se usan voces es-US (entrevistador y declarante distintos).
"""
import pathlib
import re

import boto3

AQUI = pathlib.Path(__file__).resolve().parent
GUION = AQUI / "guion-demo.txt"
SALIDA = AQUI / "entrevista-demo.mp3"
VOCES = {"Entrevistador": "Pedro", "Declarante": "Lupe"}  # voces neuronales es-US
POR_DEFECTO = "Lupe"


def main() -> None:
    polly = boto3.client("polly", region_name="us-east-1")
    audio = bytearray()
    for linea in GUION.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(Entrevistador|Declarante):\s*(.+)$", linea)
        if not m:
            continue
        resp = polly.synthesize_speech(
            Text=m.group(2),
            OutputFormat="mp3",
            VoiceId=VOCES.get(m.group(1), POR_DEFECTO),
            Engine="neural",
            LanguageCode="es-US",
        )
        audio += resp["AudioStream"].read()
    SALIDA.write_bytes(bytes(audio))
    print(f"Audio escrito en {SALIDA} ({len(audio) / 1024:.0f} KiB)")


if __name__ == "__main__":
    main()
