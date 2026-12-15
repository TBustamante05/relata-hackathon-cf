# Implementation Plan: Relata — Audio de entrevista a acta rellenada

**Branch**: `001-audio-to-template` | **Date**: 2026-12-14 | **Spec**: [spec.md](./spec.md)

## Summary

El investigador sube un audio y elige una plantilla. Un pipeline AWS sin servidores lo
transcribe (Amazon Transcribe, es-US, con marcas de tiempo), extrae cada campo con un modelo
Claude en Amazon Bedrock (salida forzada vía tool use) y **valida en código** que cada cita
exista literalmente en la transcripción antes de mostrarla. El frontend React hace polling,
muestra valor, confianza, cita y segundo por campo, reproduce el audio desde ese segundo,
permite confirmar/editar/rechazar y exporta el acta a Word/PDF. Todo se define con AWS SAM en
`us-east-1`.

## Technical Context

**Language/Version**: Python 3.12 (Lambdas); TypeScript 5 + React 18 (frontend, Vite)

**Primary Dependencies**: boto3 (Transcribe, Bedrock Runtime `converse`, S3, DynamoDB);
`python-docx` y `reportlab` (exportación, puro Python); React, Vite

**Storage**: DynamoDB tabla `casos` (PK `jobId`, TTL); S3: buckets de audios, transcripciones,
actas y sitio estático

**Testing**: pytest + moto (unitarias de Lambdas, con Bedrock/Transcribe simulados); Vitest
(frontend); prueba end-to-end manual con audio sintético (ver quickstart.md)

**Target Platform**: AWS us-east-1; navegadores modernos de escritorio

**Project Type**: web-application (frontend + backend serverless)

**Performance Goals**: plantilla lista en < 5 min para audio de 10 min (SC-001)

**Constraints**: API Gateway HTTP API corta a 30 s → la extracción con Bedrock corre en una
Lambda asíncrona; sin autenticación en MVP (acceso por `jobId` UUID no adivinable);
sin audios reales en el repo; secretos solo en entorno/SSM

**Scale/Scope**: demo; decenas de entrevistas, 1 usuario concurrente típico; 1–2 plantillas

## Constitution Check

*GATE: debe pasar antes de Phase 0. Re-evaluado tras Phase 1.*

| Principio | Estado | Cómo se cumple |
|-----------|--------|----------------|
| I. Valor demostrable | PASS | Un solo flujo end-to-end; sin Step Functions, sin auth, sin gestión de plantillas. |
| II. AWS-native | PASS | S3, Lambda, API Gateway, Transcribe, Bedrock, DynamoDB + CloudFront (gestionado) para HTTPS del sitio. |
| III. Trazabilidad (NO NEGOCIABLE) | PASS | Esquema exige `cita` + `timestamp`; la Lambda `extract` verifica la cita contra la transcripción y recalcula el segundo desde la transcripción, no del modelo (ver research.md R4). |
| IV. El humano decide | PASS | Todo campo nace `propuesto`; endpoint `update-field` para confirmar/editar/rechazar; la exportación advierte pendientes. |
| V. Español primero | PASS | `es-US` en Transcribe (es-CO no existe; ver constitución v1.1.0); prompts y UI en español. |
| VI. Sin datos sensibles | PASS | Audio sintético; sin credenciales en repo; modelo/IDs por parámetros SAM/SSM; audios con expiración de 7 días. |
| VII. Simplicidad reproducible | PASS | Un `template.yaml` SAM, un `README` con despliegue. |

Sin violaciones; no se requiere Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-audio-to-template/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── openapi.yaml
│   ├── extraction-tool.json
│   └── plantilla.schema.json
└── tasks.md             # lo genera /speckit-tasks
```

### Source Code (repository root)

```text
template.yaml                 # SAM: API, Lambdas, buckets, tabla, CloudFront, IAM
samconfig.toml.example
README.md                     # pasos de despliegue (principio VII)
backend/
├── src/
│   ├── create_job/handler.py
│   ├── process/handler.py          # disparada por S3 → inicia Transcribe
│   ├── get_job/handler.py          # estado/resultado; reclama y lanza extract
│   ├── extract/handler.py          # transcripción → Bedrock → validación de citas
│   ├── update_field/handler.py     # confirmar / editar / rechazar
│   ├── export/handler.py           # Word / PDF
│   ├── list_templates/handler.py
│   └── common/                     # transcript.py, evidence.py, prompts.py, db.py
│   ├── templates/                  # plantillas JSON (dentro del CodeUri para empaquetarse)
│   │   ├── declaracion-testigo.json
│   │   └── verificacion-convivencia.json
│   └── requirements.txt
└── tests/unit/
frontend/
├── src/{components,pages,services,i18n}/
└── tests/
samples/
└── make_synthetic_audio.py         # genera audio sintético con Amazon Polly
```

**Structure Decision**: aplicación web con `backend/` (Lambdas Python) y `frontend/` (React),
con `template.yaml` en la raíz para que `sam build/deploy` funcione sin parámetros extra. Todas
las funciones usan `CodeUri: backend/src/` y handlers `<carpeta>.handler.handler`, de modo que
`common/`, `templates/` y `requirements.txt` se empaquetan juntos.

### Desviaciones respecto al stack propuesto (justificadas)

1. **Lambda `extract` asíncrona** (invocada por `get-job`): la API HTTP corta a 30 s y Bedrock
   con una transcripción de 10 min puede acercarse. `get-job` conserva su rol (decide cuándo
   extraer y devuelve estado), pero delega la llamada a Bedrock. Sigue siendo polling, sin
   Step Functions.
2. **Lambda `update-field`**: la spec exige conservar confirmar/editar/rechazar (FR-011), lo
   que requiere escritura desde el frontend.
3. **Lambda `list-templates`**: el frontend necesita listar plantillas para elegirlas (FR-002).
4. **`export` deja de ser opcional**: la exportación es la historia P3 de la spec. Se
   implementa al final y puede recortarse a solo Word si falta tiempo.
5. **Hosting: S3 + CloudFront** (no Amplify): queda en el mismo `template.yaml`, sin conexión a
   un repositorio Git.

## Complexity Tracking

Sin violaciones de la constitución que justificar.
