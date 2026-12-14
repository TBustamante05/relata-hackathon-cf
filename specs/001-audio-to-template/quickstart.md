# Quickstart: validar Relata de extremo a extremo

Guía de validación, no de implementación. Detalles en [data-model.md](./data-model.md) y
[contracts/openapi.yaml](./contracts/openapi.yaml).

## Prerrequisitos

- Cuenta AWS con credenciales configuradas por perfil/entorno (nunca en el repo), región
  `us-east-1`.
- AWS CLI v2, AWS SAM CLI, Python 3.12, Node 20+.
- **Bedrock**: en la consola de Bedrock (us-east-1) solicitar acceso al modelo Claude elegido
  *antes* de desplegar. Anotar el ID del perfil de inferencia (`us.anthropic.claude-…`).
- Transcribe: confirmar que `es-CO` aparece como idioma de transcripción por lotes en
  us-east-1. Si no, detenerse y revisar (ver research.md R1).

## 1. Desplegar el backend

```bash
sam build
sam deploy --guided   # parámetro BedrockModelId = <ID del perfil de inferencia>
```

Salidas esperadas: `ApiUrl`, `SiteUrl` (CloudFront), nombre del bucket del sitio.

## 2. Generar audio sintético (sin datos reales)

```bash
python samples/make_synthetic_audio.py   # usa Amazon Polly; escribe samples/entrevista-demo.mp3
```

## 3. Desplegar el frontend

```bash
cd frontend && VITE_API_URL=<ApiUrl> npm run build
aws s3 sync dist/ s3://<bucket-del-sitio> --delete
```

## 4. Escenarios de validación

| # | Escenario | Resultado esperado |
|---|-----------|--------------------|
| 1 | Abrir `SiteUrl` | Carga por HTTPS (HTTP redirige); UI en español; se listan 2 plantillas |
| 2 | Subir `entrevista-demo.mp3` con `declaracion-testigo` | Estados avanzan a `LISTO` en < 5 min (SC-001) |
| 3 | Revisar cada campo con valor | Todos muestran confianza, cita textual y segundo (SC-002) |
| 4 | Campo cuyo dato no está en el guion | Aparece "sin evidencia", sin valor inventado |
| 5 | Pulsar verificar en un campo | El audio salta al segundo indicado y suena la cita |
| 6 | Filtrar "por revisar" | Aparecen todos los de confianza media/baja (SC-003) |
| 7 | Confirmar, editar y rechazar un campo; recargar | Estados se conservan; el editado mantiene la cita original |
| 8 | Exportar Word y PDF con campos pendientes | Advertencia con conteos; archivos con valores vigentes |
| 9 | Subir un `.txt` o un archivo > 100 MB | Mensaje claro en español; no se crea procesamiento |
| 10 | Dos pestañas haciendo polling al mismo `jobId` | Una sola invocación a Bedrock (revisar logs de `extract`) |

## 5. Pruebas automáticas

```bash
pytest backend/tests        # incluye validación de evidencia (cita no literal → sin_evidencia)
npm --prefix frontend test
```

## 6. Verificación de la constitución

- `git grep -nE "AKIA|aws_secret"` no devuelve nada y `git ls-files | grep -E "\.(mp3|wav|m4a)$"`
  tampoco: ningún audio se versiona, ni siquiera el sintético (se genera con el script).
- Cada campo con valor en la respuesta de `GET /jobs/{id}` trae `cita` y `timestampSegundos`.
