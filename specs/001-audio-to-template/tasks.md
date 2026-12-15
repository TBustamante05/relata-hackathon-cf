---

description: "Lista de tareas para Relata — Audio de entrevista a acta rellenada"
---

# Tasks: Relata — Audio de entrevista a acta rellenada

**Input**: Documentos de diseño en `specs/001-audio-to-template/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: La spec no pide TDD. Se incluyen solo pruebas unitarias de la lógica que sostiene la
constitución (validación de evidencia, estados) y una validación e2e manual (quickstart).

**Organization**: Tareas agrupadas por historia de usuario. US1 es el MVP demostrable.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Paralelizable (archivos distintos, sin dependencias pendientes)
- **[Story]**: US1, US2 o US3 (solo en fases de historia)
- `template.yaml` es un único archivo: sus tareas NO son [P] entre sí.
- Los campos con restricciones citan [data-model.md](./data-model.md) como `Entidad.campo`.

## Path Conventions

Aplicación web: `backend/src/`, `backend/tests/`, `frontend/src/`, `template.yaml` en la raíz.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Estructura del proyecto e inicialización

- [X] T001 Crear la estructura de directorios de `backend/src/{create_job,process,get_job,extract,update_field,export,list_templates,common,templates}`, `backend/tests/unit`, `samples/` según plan.md
- [X] T002 [P] Crear `backend/src/requirements.txt` con boto3 ≥ 1.35 (necesario para `converse`), python-docx y reportlab, y `backend/requirements-dev.txt` con pytest y moto. Debe estar dentro de `backend/src/` porque ese es el `CodeUri` que empaqueta `sam build`
- [X] T003 [P] Inicializar el frontend con Vite + React + TypeScript en `frontend/` (package.json, tsconfig, vite.config.ts) y añadir Vitest
- [X] T004 [P] Crear `samconfig.toml.example` en la raíz (sin valores sensibles; `samconfig.toml` ya está en `.gitignore`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Infraestructura y módulos comunes que TODAS las historias necesitan

**⚠️ CRITICAL**: Ninguna historia puede empezar hasta completar esta fase

- [X] T005 Definir en `template.yaml` los parámetros (`BedrockModelId`) y los recursos de datos: buckets de audios, transcripciones y actas con nombre `!Sub` por cuenta/región (research R10), cifrado, acceso público bloqueado, lifecycle de 7 días y CORS con GET/POST, cabecera `Range` y orígenes `*` en el MVP, porque no hay cookies y así se evita la dependencia circular con CloudFront (research R6, R7); en `Globals` de funciones fijar `Runtime: python3.12` y `CodeUri: backend/src/`, con handlers de la forma `<carpeta>.handler.handler` para que `common/` y `templates/` queden empaquetados; y la tabla DynamoDB `casos` con PK `jobId` y TTL sobre `Caso.expiraEn` de [data-model.md](./data-model.md)
- [X] T006 Añadir a `template.yaml` la HTTP API con CORS (`AllowOrigins: *` en el MVP, métodos GET/POST/PATCH), throttling (research R6) y el formato de errores `{mensaje}` en español
- [X] T007 [P] Implementar `backend/src/common/db.py`: acceso a DynamoDB, creación de caso, lectura, y transición de estado condicional para `Caso.estado` según las transiciones de [data-model.md](./data-model.md)
- [X] T008 [P] Implementar `backend/src/common/templates.py`: carga desde `backend/src/templates/` y validación de plantillas JSON contra `contracts/plantilla.schema.json` y tipos de `Plantilla.campos.tipo` de [data-model.md](./data-model.md)
- [X] T009 [P] Implementar `backend/src/common/http.py`: respuestas JSON, errores en español y cabeceras CORS
- [X] T010 [P] Crear `backend/src/templates/declaracion-testigo.json` y `backend/src/templates/verificacion-convivencia.json` con los campos descritos en data-model.md (datos ficticios)
- [X] T011 [P] Crear `samples/guion-demo.txt` (guion ficticio que cubre los campos de `declaracion-testigo`, dejando al menos un campo sin mencionar) y `samples/make_synthetic_audio.py` con Amazon Polly (research R11); el audio generado NO se versiona: añadir `samples/*.mp3` a `.gitignore`
- [X] T012 [P] Implementar `frontend/src/services/api.ts` (cliente tipado según `contracts/openapi.yaml`, URL desde `VITE_API_URL`) y `frontend/src/i18n/es.ts` con los textos en español
- [X] T013 [P] Crear el esqueleto de `frontend/src/App.tsx` con navegación entre pantallas (subir, resultado) y estilos base en `frontend/src/index.css`

**Checkpoint**: Base lista; pueden empezar las historias

---

## Phase 3: User Story 1 - Subir audio y obtener la plantilla rellenada con evidencia (Priority: P1) 🎯 MVP

**Goal**: Subir audio, elegir plantilla y ver cada campo con valor, confianza, cita y segundo.

**Independent Test**: Escenarios 1–4, 9 y 10 del [quickstart.md](./quickstart.md): subir el audio sintético y obtener los campos con evidencia verificable; campo no mencionado como "sin evidencia".

### Tests for User Story 1

- [X] T014 [P] [US1] Prueba unitaria de la validación de evidencia en `backend/tests/unit/test_evidence.py`: cita literal aceptada (con tildes y puntuación distintas), cita inventada → `sin_evidencia` con `motivoDescarte=cita_no_literal`, valor sin cita → `sin_evidencia`, y segundo recalculado desde la transcripción (no del modelo)
- [X] T015 [P] [US1] Prueba unitaria del parser en `backend/tests/unit/test_transcript.py` con un JSON de Transcribe de ejemplo sintético: segmentos por hablante y pausas > 1.5 s, e índice palabra→segundo

### Implementation for User Story 1

- [X] T016 [P] [US1] Implementar `backend/src/common/transcript.py`: convertir el JSON de Transcribe en segmentos `[mm:ss | Hablante N] texto` y el índice palabra→segundo (research R2)
- [X] T017 [P] [US1] Implementar `backend/src/common/evidence.py`: normalización, verificación de que `CampoExtraido.cita` sea subcadena literal, recálculo de `CampoExtraido.timestampSegundos`, asignación de `CampoExtraido.estado` (`propuesto` o `sin_evidencia`) y `CampoExtraido.motivoDescarte` según [data-model.md](./data-model.md) (research R4). Además: devolver exactamente un `CampoExtraido` por campo de la plantilla (validar `CampoExtraido.campoId` contra la plantilla, ignorar los desconocidos y completar los faltantes como `sin_evidencia`), fijar `CampoExtraido.valorOriginal` igual al valor propuesto, y derivar `CampoExtraido.hablante` del segmento de la transcripción donde empieza la cita
- [X] T018 [P] [US1] Implementar `backend/src/common/prompts.py`: prompt de sistema en español de Colombia con reglas (citar literal, no inventar, `null` si no hay evidencia, calibrar `CampoExtraido.confianza` alta/media/baja; si el mismo dato aparece con valores distintos, elegir el más sustentado y bajar la confianza a media o baja) y carga de `contracts/extraction-tool.json` (research R3)
- [X] T019 [P] [US1] Implementar `backend/src/list_templates/handler.py` para `GET /plantillas`
- [X] T020 [US1] Implementar `backend/src/create_job/handler.py` para `POST /jobs`: validar `plantillaId`, tipo de audio y nombre; crear el caso con `Caso.estado=SUBIDO`, `Caso.expiraEn` a 7 días; devolver POST prefirmado con `content-length-range` máx. 100 MB (cubre un WAV de 10 min) bajo `audio/<jobId>/` (research R6)
- [X] T021 [US1] Implementar `backend/src/process/handler.py`: evento S3, extraer `jobId` de la clave, iniciar Transcribe con `LanguageCode=es-US` (es-CO no existe; parámetro `TranscribeLanguageCode`), `ShowSpeakerLabels` y `MaxSpeakerLabels=4`, salida al bucket de transcripciones, guardar `Caso.transcripcionKey` (`<jobId>.json`) y pasar `Caso.estado` a `TRANSCRIBIENDO`; ante fallo, `ERROR` con `Caso.error` en español (research R1)
- [X] T022 [US1] Implementar `backend/src/extract/handler.py`: leer la transcripción, llamar a Bedrock `converse` con `toolChoice` forzado a `registrar_campos`, temperatura 0, aplicar `common/evidence.py`, guardar `Caso.campos` y pasar `Caso.estado` a `LISTO`; ante fallo, `ERROR` con `Caso.error` en español (research R3, R4)
- [X] T023 [US1] Implementar `backend/src/get_job/handler.py` para `GET /jobs/{jobId}`: consultar `GetTranscriptionJob`, hacer el update condicional `TRANSCRIBIENDO→EXTRAYENDO` y lanzar `extract` con `InvocationType=Event` solo al ganar; devolver estado, `audioUrl` prefirmada de 1 h y `campos` (research R5, R7)
- [X] T024 [US1] Implementar `POST /jobs/{jobId}/reintentar` en `backend/src/get_job/handler.py`: solo desde `ERROR` con `Caso.transcripcionKey` existente (409 en otro caso); hace el claim condicional `ERROR→EXTRAYENDO` y relanza `extract` (research R5)
- [X] T025 [US1] Añadir a `template.yaml` las funciones `list_templates`, `create_job`, `process` (con evento S3 sobre `audio/`), `get_job` y `extract` (timeout 120 s), con IAM de mínimo privilegio por función: `process` (`transcribe:StartTranscriptionJob`, lectura del bucket de audios, escritura en el de transcripciones, DynamoDB); `get_job` (`transcribe:GetTranscriptionJob`, `s3:GetObject` de audios, DynamoDB, `lambda:InvokeFunction` sobre `extract`); `extract` (lectura del bucket de transcripciones, DynamoDB, `bedrock:InvokeModel` sobre el modelo configurado); `create_job` (`s3:PutObject` sobre audios para el POST prefirmado, DynamoDB); rutas de la API; y los outputs `ApiUrl`
- [X] T026 [P] [US1] Implementar `frontend/src/pages/UploadPage.tsx`: lista de plantillas, selección de archivo con validación de tipo y tamaño (máx. 100 MB) con mensajes en español, y subida con el POST prefirmado
- [X] T027 [P] [US1] Implementar `frontend/src/components/FieldCard.tsx`: valor, insignia de confianza, cita textual, segundo con formato mm:ss, etiqueta discreta del hablante y estado "sin evidencia" cuando no hay valor
- [X] T028 [US1] Implementar `frontend/src/pages/ResultPage.tsx`: polling a `GET /jobs/{jobId}` con indicador de avance por estado, recuperación del resultado al volver (jobId en la URL y último `jobId` en localStorage, con try/catch), manejo de `ERROR` con botón de reintento visible solo si el caso tiene transcripción, y lista de `FieldCard`
- [ ] T029 [US1] Despliegue de prueba (`sam build && sam deploy --guided`), generar el audio sintético con `samples/make_synthetic_audio.py`, levantar el frontend local con `npm run dev` y `VITE_API_URL` apuntando a `ApiUrl`, y ejecutar los escenarios 2–4, 9 y 10 del quickstart.md; corregir lo que falle

**Checkpoint**: US1 funciona de punta a punta y se puede demostrar sola

---

## Phase 4: User Story 2 - Verificar y corregir los campos (Priority: P2)

**Goal**: Reproducir el audio desde la cita, filtrar lo dudoso y confirmar, editar o rechazar.

**Independent Test**: Escenarios 5–7 del [quickstart.md](./quickstart.md).

### Tests for User Story 2

- [X] T030 [P] [US2] Prueba unitaria en `backend/tests/unit/test_update_field.py`: confirmar, editar (conserva `valorOriginal` y cita), rechazar, editar sin valor → 400, y campo `sin_evidencia` completado a mano pasa a `editado` sin cita

### Implementation for User Story 2

- [X] T031 [US2] Implementar `backend/src/update_field/handler.py` para `PATCH /jobs/{jobId}/campos/{campoId}` aplicando las reglas de `CampoExtraido.estado`, `CampoExtraido.valor` y `CampoExtraido.valorOriginal` de [data-model.md](./data-model.md); solo permitido con `Caso.estado=LISTO` (409 en otro caso)
- [X] T032 [US2] Añadir la función `update_field` y su ruta a `template.yaml` con permisos DynamoDB acotados a la tabla `casos`
- [X] T033 [P] [US2] Implementar `frontend/src/components/AudioPlayer.tsx`: elemento `<audio>` con `audioUrl` y salto a `currentTime` al pedir verificar un segundo, expuesto por contexto o ref
- [X] T034 [US2] Extender `frontend/src/components/FieldCard.tsx` con botón "Verificar" (salta el audio al segundo de la cita) y acciones confirmar, editar y rechazar con estado visible
- [X] T035 [US2] Extender `frontend/src/pages/ResultPage.tsx`: reproductor fijo, resaltado de campos de confianza media/baja, filtro "por revisar", contador de pendientes y llamadas a `PATCH`; el editado muestra la cita original
- [ ] T036 [US2] Ejecutar los escenarios 5–7 del quickstart.md en el despliegue y corregir lo que falle

**Checkpoint**: US1 y US2 funcionan; el flujo de revisión está completo

---

## Phase 5: User Story 3 - Exportar el acta (Priority: P3)

**Goal**: Descargar el acta en Word o PDF con los valores vigentes y advertencia de pendientes.

**Independent Test**: Escenario 8 del [quickstart.md](./quickstart.md).

- [X] T037 [P] [US3] Implementar `backend/src/export/render.py`: generar `.docx` con python-docx y `.pdf` con reportlab usando el valor vigente de `CampoExtraido.valor` por `CampoExtraido.estado` (`rechazado` → vacío; `editado` sin cita → "ingresado manualmente"; `propuesto` → solo si el llamador indica `incluirSinConfirmar` y marcado "(sin confirmar)", si no queda vacío) y calcular los conteos sin confirmar y sin evidencia
- [X] T038 [US3] Implementar `backend/src/export/handler.py` para `POST /jobs/{jobId}/exportar`: validar `formato`, guardar en el bucket de actas bajo `acta/<jobId>/` y devolver URL prefirmada de 1 h con el objeto `pendientes` (FR-014)
- [X] T039 [US3] Añadir la función `export` y su ruta a `template.yaml` con permisos de lectura de la tabla y escritura del bucket de actas
- [X] T040 [US3] Implementar `frontend/src/components/ExportDialog.tsx`: elegir Word o PDF, mostrar la advertencia de pendientes con las opciones "Exportar de todas formas" (envía `incluirSinConfirmar`) y "Volver a revisar", y descargar; integrarlo en `frontend/src/pages/ResultPage.tsx`
- [ ] T041 [US3] Ejecutar el escenario 8 del quickstart.md; si el empaquetado de python-docx o reportlab falla y no hay tiempo, dejar solo Word y anotarlo en el README

**Checkpoint**: Las tres historias funcionan de extremo a extremo

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Hosting público, entrega y verificación de la constitución

- [X] T042 Añadir a `template.yaml` el bucket privado del sitio, CloudFront con OAC, redirección a HTTPS, fallback 403/404 → `index.html` y outputs `SiteUrl` y nombre del bucket (research R8)
- [X] T043 Construir el frontend con `VITE_API_URL`, publicarlo con `aws s3 sync` e invalidar CloudFront; verificar el escenario 1 del quickstart.md
- [X] T044 [P] Revisar `template.yaml`: mínimo privilegio por función, buckets privados y cifrados, ningún secreto ni ID de cuenta literal
- [X] T045 [P] Verificación de constitución del quickstart.md (sección 6): sin secretos ni audios (ni siquiera el sintético) en el diff y todo campo con valor trae `cita` y `timestampSegundos`
- [ ] T046 Ejecutar el recorrido completo de los 10 escenarios del quickstart.md con el audio sintético sobre la URL pública, registrando los tiempos de SC-001 (procesamiento), SC-004 (verificar un campo) y SC-006 (flujo completo), y una prueba de usabilidad con una persona no técnica para SC-005
- [ ] T047 [P] Actualizar `README.md`: reemplazar las URL de demo y video, quitar la nota de estado y confirmar que los pasos de despliegue coinciden con lo probado

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: sin dependencias.
- **Foundational (Phase 2)**: depende de Setup; bloquea todas las historias.
- **US1 (Phase 3)**: depende de Foundational. Es el MVP.
- **US2 (Phase 4)**: depende de Foundational; necesita casos en `LISTO` de US1 para validarse, y comparte `FieldCard.tsx` y `ResultPage.tsx` con US1 (extiende, por lo que va después).
- **US3 (Phase 5)**: depende de Foundational; necesita casos en `LISTO` (US1) y valores revisados (US2) para una prueba completa, pero la exportación en sí puede probarse con casos sin revisar.
- **Polish (Phase 6)**: T042–T043 pueden adelantarse tras T029 para tener URL pública temprano; el resto depende de las historias.

### Within Each Story

- Tareas de `common/` antes de los handlers que las usan.
- Handlers antes de su registro en `template.yaml`.
- Backend desplegado antes de la prueba manual del frontend.
- Las tareas sobre `template.yaml` (T005, T006, T025, T032, T039, T042) se hacen en serie.

### Parallel Opportunities

- Setup: T002, T003, T004.
- Foundational: T007–T013 tras T005/T006.
- US1: T014–T015 (pruebas) y T016–T019 en paralelo; T026–T027 en paralelo con el backend.
- US2: T030 y T033 en paralelo.
- US3: T037 en paralelo con la maqueta de T040.

### Parallel Example: User Story 1

```bash
# Módulos comunes en paralelo:
Task: "transcript.py en backend/src/common/transcript.py"
Task: "evidence.py en backend/src/common/evidence.py"
Task: "prompts.py en backend/src/common/prompts.py"
Task: "list_templates en backend/src/list_templates/handler.py"

# Frontend de US1 en paralelo con el backend:
Task: "UploadPage en frontend/src/pages/UploadPage.tsx"
Task: "FieldCard en frontend/src/components/FieldCard.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Completar Phase 1 y Phase 2.
2. Completar Phase 3 (US1).
3. **Detenerse y validar** con el audio sintético (T029).
4. Adelantar T042–T043 para tener la URL pública HTTPS.

### Incremental Delivery

1. Setup + Foundational → base lista.
2. US1 → validar → demo mínima (MVP).
3. US2 → validar → demo con revisión humana.
4. US3 → validar → flujo completo.
5. Polish → entrega (README, video, URL).

### Recorte si falta tiempo

Orden de sacrificio: PDF (dejar solo Word) → pruebas T030 → `verificacion-convivencia.json`
→ reintento (T024). No se recorta nada de la validación de evidencia (T014, T017), porque es el
principio III de la constitución.

---

## Notes

- [P] = archivos distintos, sin dependencias pendientes.
- Confirmar el acceso a Bedrock y el idioma de Transcribe (`es-US`, ver research R1) antes de T029 (quickstart, prerrequisitos).
- Hacer commit tras cada tarea o grupo lógico.
- Audio de la demo: solo el sintético; nunca audios reales en el repo.
