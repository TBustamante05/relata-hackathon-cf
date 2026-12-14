# Data Model: Relata

## Plantilla (archivo JSON, solo lectura)

| Atributo | Tipo | Notas |
|----------|------|-------|
| `id` | string | slug, único (ej. `declaracion-testigo`) |
| `nombre` | string | Visible al usuario, en español |
| `descripcion` | string | |
| `campos[]` | lista | Ver abajo |

**Campo de plantilla**: `id` (slug), `etiqueta` (texto visible), `pregunta` (qué debe buscar la
IA en el audio), `tipo` ∈ {`texto`, `fecha`, `numero`, `si_no`, `lista`}, `requerido` (bool,
solo informativo para la exportación).

**Ejemplos incluidos en el MVP**
1. `declaracion-testigo` — Declaración de testigo: nombre del declarante, documento de identidad,
   relación con el causante, tiempo de conocimiento, fecha del fallecimiento, convivencia con el
   solicitante (sí/no), tiempo de convivencia, dependencia económica (sí/no), observaciones.
2. `verificacion-convivencia` — Verificación de convivencia: nombre del solicitante, dirección de
   residencia, fecha de inicio de convivencia, fecha de fin, personas que habitaban el hogar,
   quién aportaba al sostenimiento, existencia de hijos en común.

Todos los datos de ejemplo son ficticios.

## Caso (item de DynamoDB, tabla `casos`)

PK `jobId` (UUID4). Un item por entrevista: este "Caso" técnico equivale a la **Entrevista** de
la spec. No debe confundirse con el "caso de reclamación" del dominio, que agrupa 6 o 7
entrevistas (fuera del MVP). La tabla se llama `casos` por convención del proyecto.

| Atributo | Tipo | Descripción |
|----------|------|-------------|
| `jobId` | S | Identificador no adivinable |
| `estado` | S | `SUBIDO`, `TRANSCRIBIENDO`, `TRANSCRITO`, `EXTRAYENDO`, `LISTO`, `ERROR` |
| `plantillaId` | S | Referencia a la plantilla |
| `audioKey` | S | Clave S3 del audio |
| `nombreArchivo` | S | Nombre original |
| `transcripcionKey` | S | Clave S3 del JSON de Transcribe (cuando existe) |
| `campos` | L | Lista de Campo extraído (cuando `LISTO`) |
| `error` | S | Mensaje comprensible en español (cuando `ERROR`) |
| `creadoEn` | S | ISO 8601 UTC |
| `actualizadoEn` | S | ISO 8601 UTC |
| `expiraEn` | N | TTL (epoch), 7 días |

### Transiciones de estado

```
SUBIDO → TRANSCRIBIENDO → TRANSCRITO → EXTRAYENDO → LISTO
              │                │             │
              └────────────────┴─────────────┴──→ ERROR ──(reintentar)──→ TRANSCRITO
```

- `TRANSCRIBIENDO → EXTRAYENDO` mediante update condicional (un solo ganador).
- Reintento solo desde `ERROR` y solo si existe `transcripcionKey`; si el error fue de
  transcripción, se pide subir de nuevo.

## Campo extraído (elemento de `campos`)

| Atributo | Tipo | Reglas de validación |
|----------|------|----------------------|
| `campoId` | S | Debe existir en la plantilla; hay exactamente un campo extraído por campo de plantilla (los faltantes se completan como `sin_evidencia`) |
| `valor` | S \| null | `null` si `sin_evidencia` |
| `confianza` | S | `alta` \| `media` \| `baja`; `null` si sin evidencia |
| `cita` | S \| null | Subcadena literal de la transcripción (comparación normalizada); obligatoria si hay `valor` |
| `timestampSegundos` | N \| null | Calculado desde la transcripción, no desde el modelo; obligatorio si hay `cita` |
| `hablante` | S \| null | Etiqueta de Transcribe (ej. `spk_0`), informativa; se deriva del segmento de la transcripción donde empieza la cita, no del modelo |
| `estado` | S | `propuesto` \| `confirmado` \| `editado` \| `rechazado` \| `sin_evidencia` |
| `valorOriginal` | S \| null | Valor propuesto por la IA; se fija al crear el campo y se conserva al editar |
| `motivoDescarte` | S \| null | Ej. `cita_no_literal`; solo para auditoría de `sin_evidencia` |

### Reglas (de la constitución y la spec)

- Un campo con `valor` y sin `cita` + `timestampSegundos` **no puede** guardarse (III, FR-005/006).
- Todo campo nace `propuesto` o `sin_evidencia`; solo una acción del investigador lo pasa a
  `confirmado`/`editado`/`rechazado` (IV, FR-011/012).
- Al `editar`: `valor` = nuevo valor, `valorOriginal` y `cita` originales se conservan, `estado`
  = `editado`.
- Al `rechazar`: `valor` se considera vacío en la exportación; los datos originales se conservan.
- Un campo `sin_evidencia` puede ser completado a mano por el investigador (pasa a `editado`,
  sin cita) y la exportación lo marca "ingresado manualmente".

## Transcripción (objeto S3, no en DynamoDB)

JSON crudo de Amazon Transcribe en el bucket de transcripciones. `extract` deriva de él los
segmentos `{inicio, fin, hablante, texto}` y el índice palabra→segundo usado en la validación.

## Acta (objeto S3)

Archivo `.docx` o `.pdf` en el bucket de actas, `acta/<jobId>/<timestamp>.<ext>`, con expiración
a los 7 días. Se genera a demanda desde el estado actual del Caso.
