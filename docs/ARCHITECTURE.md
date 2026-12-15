```mermaid
flowchart TD
    U["Investigador — Web App React"] -->|"1. Crea caso + elige plantilla"| AG["API Gateway"]
    AG --> L1["Lambda create-job"]
    L1 -->|"URL prefirmada"| U
    U -->|"2. Sube audio directo"| S3A[("S3: audios")]
    S3A -->|"evento S3"| L2["Lambda process"]
    L2 -->|"StartTranscriptionJob es-US"| TR["Amazon Transcribe"]
    TR -->|"transcript JSON"| S3T[("S3: transcripciones")]
    U -->|"3. Poll estado/resultado"| AG
    AG --> L3["Lambda get-job"]
    L3 -->|"si Transcribe terminó: transcript + plantilla"| BR["Claude (API de Anthropic;\nBedrock como alternativa)"]
    BR -->|"JSON: campo + confianza + evidencia + timestamp"| L3
    L3 --> DB[("DynamoDB: casos")]
    U -->|"4. Exporta acta Word/PDF"| S3O[("S3: actas")]
```