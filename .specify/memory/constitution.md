<!--
Sync Impact Report
- Version change: (unfilled template) → 1.0.0
- Modified principles: none renamed (initial ratification)
- Added principles: I. Valor demostrable sobre completitud; II. AWS-native;
  III. Trazabilidad de la evidencia (NO NEGOCIABLE); IV. El humano decide;
  V. Español primero (es-CO); VI. Sin datos sensibles en el repositorio;
  VII. Simplicidad reproducible
- Added sections: Restricciones Técnicas y de Datos; Flujo de Desarrollo y Puertas de Calidad
- Removed sections: none
- Templates requiring updates: none modified (templates read the constitution at runtime)
- Follow-up TODOs: none
-->
# Relata Constitution

## Core Principles

### I. Valor demostrable sobre completitud
Relata prioriza un MVP funcional de extremo a extremo (audio → transcripción → extracción →
revisión del investigador) sobre la cobertura de funcionalidades.

- Toda funcionalidad MUST justificarse por su contribución a la demo; lo no imprescindible
  queda fuera del alcance.
- Cada spec MUST poder demostrarse de forma independiente y completa antes de iniciar la siguiente.
- Las mejoras "deseables" MUST registrarse como trabajo futuro, no implementarse.

Razón: el valor se mide en lo que se puede mostrar funcionando, no en lo planeado.

### II. AWS-native
Toda la infraestructura MUST usar servicios gestionados de AWS: S3, Lambda, API Gateway,
Amazon Transcribe, Amazon Bedrock y DynamoDB.

- No se introducen servidores propios, contenedores autogestionados ni servicios de terceros
  para cómputo, almacenamiento, transcripción o inferencia.
- Un servicio AWS gestionado adicional MAY añadirse solo si se justifica por escrito en el plan.

Razón: reduce la operación y mantiene una única superficie de despliegue, seguridad y facturación.

### III. Trazabilidad de la evidencia (NO NEGOCIABLE)
Cada dato extraído MUST rastrearse a una cita textual del audio y a su marca de tiempo.

- Todo campo extraído almacena: valor, cita textual literal y marca de tiempo (inicio/fin).
- La interfaz MUST NOT mostrar un campo relleno sin su fuente; si no hay evidencia, el campo
  se muestra vacío o como "sin evidencia".
- La cita MUST existir literalmente en la transcripción; las citas inventadas o parafraseadas
  se rechazan en la validación.

Razón: un dato sin fuente verificable no es utilizable en un contexto de investigación.

### IV. El humano decide
La IA propone y marca su nivel de confianza; el investigador revisa y confirma.

- Ningún dato extraído se considera cierto hasta que una persona lo confirme o edite.
- Cada campo MUST exponer su estado (propuesto, confirmado, editado, rechazado) y su confianza.
- Las acciones del investigador MUST prevalecer sobre cualquier valor generado por el modelo.

Razón: la responsabilidad sobre la información recae en la persona, no en el modelo.

### V. Español primero
La interfaz, los prompts y la transcripción MUST estar en español de Colombia (es-CO).

- Amazon Transcribe se configura con el código de idioma `es-CO`.
- Los prompts a Bedrock se redactan en español y las salidas se esperan en español.
- Todo texto visible al usuario MUST estar en español; el código y los identificadores
  MAY estar en inglés.

Razón: los usuarios y el material de origen son hispanohablantes colombianos.

### VI. Sin datos sensibles en el repositorio
Las credenciales MUST gestionarse mediante variables de entorno o AWS Systems Manager
Parameter Store (SSM).

- Los audios reales MUST NOT ingresar al repositorio bajo ninguna circunstancia.
- La demo MUST usar audio sintético.
- Archivos `.env`, claves y credenciales MUST estar en `.gitignore`.

Razón: los testimonios pueden contener información personal y sensible de víctimas o testigos.

### VII. Simplicidad reproducible
La infraestructura MUST definirse como código con AWS SAM.

- El README MUST documentar los pasos de despliegue de modo que un tercero pueda reproducir
  el sistema desde cero.
- Se prefiere la solución más simple que satisfaga el requisito (YAGNI); la complejidad
  adicional MUST justificarse.

Razón: un sistema que nadie más puede desplegar no es una demo verificable.

## Restricciones Técnicas y de Datos

- Stack fijo: S3 (audio y transcripciones), Lambda, API Gateway, Transcribe, Bedrock, DynamoDB.
- El esquema de datos MUST conservar, por cada campo extraído: valor, cita, marca de tiempo,
  confianza y estado de revisión (apoya los principios III y IV).
- El acceso a buckets y tablas MUST seguir el mínimo privilegio vía roles IAM definidos en SAM.
- Los buckets de audio MUST ser privados y con cifrado en reposo.

## Flujo de Desarrollo y Puertas de Calidad

- Cada especificación y plan MUST incluir una verificación contra esta constitución
  (Constitution Check).
- Una funcionalidad se considera terminada solo si se demuestra end-to-end con audio sintético.
- Antes de fusionar: confirmar que no hay secretos ni audios reales en el diff, que cada campo
  mostrado tiene cita y marca de tiempo, y que el texto de interfaz está en español.
- El despliegue MUST poder reproducirse con los pasos del README.

## Governance

Esta constitución prevalece sobre cualquier otra práctica del proyecto.

- **Enmiendas**: se proponen por escrito, con justificación y análisis de impacto sobre specs y
  planes existentes; requieren aprobación del equipo y actualización de la versión y fecha.
- **Versionado** (semántico): MAJOR para eliminar o redefinir principios de forma incompatible;
  MINOR para añadir principios o ampliar guía de forma material; PATCH para aclaraciones.
- **Cumplimiento**: toda revisión de PR y todo plan MUST verificar el cumplimiento. El principio III
  no admite excepciones; las desviaciones de los demás MUST justificarse y documentarse.

**Version**: 1.0.0 | **Ratified**: 2026-12-14 | **Last Amended**: 2026-12-14
