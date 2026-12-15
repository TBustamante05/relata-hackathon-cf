# Research: Relata

Todas las incertidumbres del Technical Context quedan resueltas aquí.

## R1. Transcripción: Amazon Transcribe es-US con hablantes

- **Decision**: trabajo batch (`StartTranscriptionJob`) con `LanguageCode=es-US` (parámetro `TranscribeLanguageCode`),
  `Settings={ShowSpeakerLabels: true, MaxSpeakerLabels: 4}`, salida JSON a
  `s3://<bucket-transcripciones>/<jobId>.json`. El `jobId` de Relata se usa como
  `TranscriptionJobName`.
- **Rationale**: batch entrega marcas de tiempo por palabra y `audio_segments`/`speaker_labels`.
  Streaming no aporta nada a un flujo de subir-y-esperar.
- **Alternatives**: Whisper en SageMaker (rompe el principio II y añade operación).
- **Verificación realizada (2026-12-14)**: `es-CO` NO existe en Transcribe; el servicio solo acepta
  `es-ES`, `es-MX` y `es-US` como español. Se elige `es-US` (español de América Latina, el más
  cercano al colombiano y el mismo de las voces de Polly de la demo). Enmienda: constitución v1.1.0.

## R2. Normalizar la transcripción para el modelo

- **Decision**: convertir el JSON de Transcribe en segmentos `[mm:ss | Hablante N] texto`
  (unidos por hablante y pausas > 1.5 s). Se envía al modelo esa versión con el segundo de inicio
  de cada segmento; se conserva en memoria el índice palabra→segundo para R4.
- **Rationale**: reduce tokens y da al modelo anclas de tiempo legibles.
- **Alternatives**: enviar el JSON crudo (caro y ruidoso).

## R3. Extracción con Bedrock: Converse API + tool use forzado

- **Decision**: `bedrock-runtime.converse` con `toolConfig` que define una única herramienta
  `registrar_campos` y `toolChoice={"tool": {"name": "registrar_campos"}}`. El esquema de la
  herramienta está en `contracts/extraction-tool.json`. Temperatura 0. Prompt de sistema en
  español de Colombia con reglas: citar literalmente, no inventar, devolver `null` si no hay
  evidencia, calibrar confianza.
- **Rationale**: tool use forzado garantiza JSON estructurado; Converse permite cambiar de modelo
  Claude sin reescribir código.
- **Modelo**: parámetro SAM `BedrockModelId` (perfil de inferencia `us.anthropic.claude-…`).
  No se fija en código; se obtiene del acceso concedido en la consola. **Precondición**: solicitar
  acceso al modelo en la consola de Bedrock *antes* de desplegar.
- **Alternatives**: pedir JSON en texto libre y parsear (frágil).

## R4. Garantía de trazabilidad (principio III)

- **Decision**: el modelo propone `cita` y `timestamp_segundos`, pero `extract` los **verifica**:
  1. Normaliza (minúsculas, sin tildes, sin puntuación, espacios colapsados) la cita y la
     transcripción.
  2. Si la cita no es subcadena de la transcripción → el campo se guarda como
     `sin_evidencia` (valor nulo) y se registra el motivo `cita_no_literal`.
  3. Si lo es → el `timestamp_segundos` definitivo es el inicio de la primera palabra de la cita
     según Transcribe (el valor del modelo se descarta).
  4. Si el modelo devuelve valor sin cita → `sin_evidencia`.
- **Rationale**: es lo que hace cumplir FR-005/FR-006/SC-002 de forma comprobable y testeable
  sin depender del modelo.
- **Alternatives**: confiar en el modelo (viola el principio III).

## R5. Orquestación y límite de 30 s de API Gateway

- **Decision**: estados en DynamoDB: `SUBIDO → TRANSCRIBIENDO → TRANSCRITO → EXTRAYENDO →
  LISTO | ERROR`. `process` (evento S3) lanza Transcribe y marca `TRANSCRIBIENDO`. En cada
  polling, `get-job` consulta `GetTranscriptionJob`; al completar hace un **update condicional**
  `TRANSCRIBIENDO→EXTRAYENDO` (solo un poll lo gana) e invoca `extract` con
  `InvocationType=Event`; los demás polls solo devuelven estado.
- **Rationale**: evita llamadas duplicadas a Bedrock (costo) y respeta el límite de 30 s.
  `extract` tiene timeout de 120 s; si falla, marca `ERROR` con mensaje y el usuario puede
  reintentar (`POST /jobs/{id}/reintentar`, que repite desde `TRANSCRITO`).
- **Alternatives**: EventBridge/Step Functions (fuera del MVP, previsto como mejora posterior).

## R6. Subida del audio y control de abuso (sitio público sin login)

- **Decision**: `create-job` devuelve una **URL POST prefirmada** (`generate_presigned_post`)
  con `content-length-range` (máx. 100 MB, para cubrir un WAV de 10 min) y tipo `audio/*`; el objeto se guarda como
  `audio/<jobId>/<archivo>`. Lifecycle S3: audios y transcripciones expiran a los 7 días; TTL
  en DynamoDB a los 7 días. Throttling en la API (p. ej. 5 req/s, ráfaga 10) y `jobId` UUID4.
- **Rationale**: sin autenticación, el costo de Bedrock/Transcribe es el riesgo principal; el
  límite de tamaño y el throttling lo acotan. Eliminar datos pronto reduce exposición (VI).
- **Alternatives**: Cognito (fuera de alcance del MVP).

## R7. Reproducción del audio con salto a segundo

- **Decision**: `get-job` incluye `audioUrl` (GET prefirmado, 1 h). El frontend usa un elemento
  `<audio>` y fija `currentTime = timestamp_segundos`. CORS del bucket permite GET con
  cabecera `Range`.
- **Rationale**: no requiere librerías; funciona en navegadores modernos.

## R8. Hosting del frontend

- **Decision**: bucket S3 privado + CloudFront con OAC, HTTPS obligatorio (redirect-to-https),
  respuesta de error 403/404 → `index.html`. Desplegado con `aws s3 sync` + invalidación (pasos
  en README). La URL de la API se inyecta en build vía `VITE_API_URL`.
- **Rationale**: todo en el mismo `template.yaml`; Amplify exige conexión a Git.

## R9. Exportación Word/PDF

- **Decision**: Lambda `export` con `python-docx` (Word) y `reportlab` (PDF), ambos puro Python,
  empaquetados por `sam build`. Guarda en el bucket de actas y devuelve URL prefirmada de
  descarga. Usa el valor vigente por campo (confirmado/editado; rechazado → vacío;
  propuesto → vacío por defecto; solo si el investigador elige "Exportar de todas formas"
  (`incluirSinConfirmar`) se incluye marcado "(sin confirmar)"). Así ningún valor de IA llega al
  acta como cierto sin una decisión humana (principio IV).
- **Rationale**: sin binarios nativos ni capas externas.
- **Alternatives**: LibreOffice en capa (pesado); exportar en el navegador (aceptable como
  plan B si falla el empaquetado).

## R10. Dependencia circular SAM bucket ↔ Lambda

- **Decision**: nombrar el bucket de audios con `!Sub "relata-audio-${AWS::AccountId}-${AWS::Region}"`
  y referenciar ese nombre (no `!Ref` al recurso) en las políticas de la Lambda `process`.
- **Rationale**: evita el ciclo clásico entre la notificación S3 y el rol de la Lambda.

## R11. Audio sintético para la demo

- **Decision**: `samples/make_synthetic_audio.py` genera audio con Amazon Polly (voz
  hispanohablante, p. ej. es-US/es-MX; Polly no ofrece es-CO) a partir de un guion ficticio que
  cubre los campos de las plantillas. El guion se versiona; el MP3 generado NO (se reproduce con el script y está en `.gitignore`).
- **Rationale**: cumple el principio VI y es reproducible por terceros.
- **Riesgo**: el acento difiere del colombiano; la transcripción usa es-US y se valida en el
  quickstart.

## R12. Plantillas

- **Decision**: JSON versionado en `backend/src/templates/` (empaquetado con las Lambdas), esquema en
  `contracts/plantilla.schema.json`. Tipos admitidos: `texto`, `fecha`, `numero`, `si_no`,
  `lista`. `list-templates` las sirve; `create-job` valida el `plantillaId`.
- **Rationale**: no requiere tabla ni consola de administración (fuera de alcance).
