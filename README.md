# Relata

> De la entrevista grabada al acta verificable, en minutos.

**Demo en línea:** https://dq5sgl0ijj2vy.cloudfront.net · **Video de presentación:** https://youtu.be/lHOCmj6-dJM

**Probarla sin grabar nada:** abre la demo, entra a *Nueva entrevista* y pulsa
**«Probar con la demostración»**. Usa una entrevista sintética de 55 segundos con la plantilla
«Declaración de testigo» (voces de Amazon Polly, datos ficticios). El guion está en
[`samples/guion-demo.txt`](samples/guion-demo.txt).

> **Estado:** desplegada y verificada de punta a punta con el audio de demostración
> (subida → transcripción → extracción con citas → revisión → exportación a DOCX y PDF).
> Topes de la demo: 30 casos al día, audios de hasta 10 MB.

## El problema

Los investigadores de casos de reclamación de pensiones graban entrevistas como evidencia
(6 o 7 por caso, de 2 a 10 minutos cada una). Luego las escuchan y rellenan a mano plantillas
para subirlas a la plataforma de Colpensiones. Es lento y propenso a error: si entienden mal
algo, devuelven el audio y repiten. Un caso toma cerca de **2 horas solo en escuchar y
transcribir**.

## La solución

El investigador sube el audio y elige una plantilla. Relata transcribe y, con IA, rellena los
campos. Para **cada campo** muestra el valor extraído, un nivel de confianza (alta, media o
baja) y la **cita textual con el segundo exacto** en que se dijo, para verificarlo sin volver a
escuchar. El investigador revisa lo dudoso, corrige y exporta el acta en Word o PDF.

- **Trazabilidad:** si la cita no existe literalmente en la transcripción, el campo queda como
  "sin evidencia".
- **El humano decide:** nada se da por cierto hasta que el investigador lo confirma o edita.
- **Impacto estimado:** de ~2 horas a ~15–30 minutos por caso.

## Arquitectura

```mermaid
flowchart TD
    U["Investigador — Web React"] -->|"1. Crea caso y elige plantilla"| AG["API Gateway"]
    AG --> L1["Lambda create-job"]
    L1 -->|"POST prefirmado"| U
    U -->|"2. Sube audio"| S3A[("S3: audios")]
    S3A -->|"evento S3"| L2["Lambda process"]
    L2 -->|"StartTranscriptionJob es-US"| TR["Amazon Transcribe"]
    TR -->|"transcripción JSON"| S3T[("S3: transcripciones")]
    U -->|"3. Consulta estado"| AG
    AG --> L3["Lambda get-job"]
    L3 -->|"Transcribe terminó"| L4["Lambda extract"]
    L4 -->|"transcripción + campos"| BR["Claude (API de Anthropic;\nBedrock como alternativa)"]
    BR -->|"campo, confianza, cita, segundo"| L4
    L4 -->|"valida cita literal"| DB[("DynamoDB: casos")]
    U -->|"4. Confirma, edita, exporta"| AG
    AG --> L5["Lambdas update-field y export"]
    L5 --> S3O[("S3: actas")]
```

`extract` verifica cada cita contra la transcripción y recalcula el segundo desde ella, no
desde el modelo.

## Servicios de AWS usados

| Servicio | Uso en Relata |
|---|---|
| Amazon S3 | Audios, transcripciones, actas y sitio estático |
| Amazon Transcribe | Audio a texto en español (es-US), con marcas de tiempo y hablantes |
| Claude (API de Anthropic; Amazon Bedrock como alternativa por configuración) | Rellena la plantilla; devuelve confianza, cita y segundo |
| AWS Lambda | Lógica del backend en Python 3.12 |
| Amazon API Gateway | API HTTP para el frontend |
| Amazon DynamoDB | Estado de los casos y campos extraídos |
| Amazon CloudFront | Entrega HTTPS del sitio |
| IAM y CloudWatch | Permisos mínimos y registros |

**Stack:** React + Vite + TypeScript · Python 3.12 · AWS SAM · región `us-east-1`.
Detalle técnico en [`specs/001-audio-to-template/`](specs/001-audio-to-template/).

## Despliegue

Requisitos: cuenta AWS con credenciales por perfil o variables de entorno (nunca en el repo),
AWS CLI v2, AWS SAM CLI, Python 3.12 y Node 20+. El modelo se puede usar de dos formas: **Amazon Bedrock** (por
defecto; las cuentas nuevas pueden tardar en tener cuota, solicita acceso al modelo Claude en
us-east-1) o la **API directa de Anthropic**, pasando `AnthropicApiKey` al desplegar (la key
es un parámetro cifrado del stack, nunca va en el repo).

```bash
# Audio de demostración (opcional, no se versiona): genera samples/ y frontend/public/demo/
python samples/make_synthetic_audio.py

# Backend
sam build
sam deploy --guided        # opcional: AnthropicApiKey=<key>, MaxCasosDia, DemoActiva (interruptor de emergencia)

# Frontend
cd frontend
VITE_API_URL=<ApiUrl> npm run build
aws s3 sync dist/ s3://<bucket-del-sitio> --delete
```

`ApiUrl`, `SiteUrl` y el bucket del sitio salen como outputs de `sam deploy`. La validación de
extremo a extremo está en [`quickstart.md`](specs/001-audio-to-template/quickstart.md).

## Roadmap

Integración con Colpensiones · usuarios y roles · varias entrevistas por caso · video y otros
idiomas · orquestación con Step Functions y EventBridge.

## Nota de privacidad

La demo usa **audio sintético**; ningún audio real entra al repositorio. Las credenciales se
gestionan con variables de entorno o SSM. Audios y transcripciones se eliminan a los 7 días.
Con la API de Anthropic, el texto de la transcripción sale de AWS hacia ese proveedor; con Bedrock
permanece dentro de AWS, que es el camino previsto para datos reales.
