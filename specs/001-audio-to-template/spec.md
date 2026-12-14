# Feature Specification: Relata — Audio de entrevista a acta rellenada

**Feature Branch**: `001-audio-to-template`

**Created**: 2026-12-14

**Status**: Draft

**Input**: User description: "Relata: herramienta web para investigadores de casos de reclamación de pensiones. El investigador sube el audio de una entrevista y elige una plantilla; Relata transcribe y rellena los campos con IA, mostrando valor, confianza (alta/media/baja), cita textual y segundo exacto. El investigador revisa, corrige y exporta el acta (Word/PDF)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Subir audio y obtener la plantilla rellenada con evidencia (Priority: P1)

Un investigador abre la página web, sube el audio de una entrevista (en español, de 2 a 10 minutos) y elige una plantilla predeterminada. Al cabo de pocos minutos ve la plantilla con sus campos rellenados. Cada campo muestra el valor extraído, su nivel de confianza (alta, media o baja), la cita textual del audio de donde sale y el segundo exacto en que se dijo.

**Why this priority**: Es el valor central de Relata: pasar de horas de escucha y transcripción manual a una plantilla preliminar con evidencia verificable. Sin esto no hay producto.

**Independent Test**: Subir un audio sintético de entrevista y elegir una plantilla; verificar que en minutos aparece la plantilla con valor, confianza, cita y segundo para cada campo con evidencia.

**Acceptance Scenarios**:

1. **Given** un audio válido en español y una plantilla elegida, **When** el investigador inicia el procesamiento, **Then** ve el avance del proceso y, al terminar, la plantilla con todos sus campos.
2. **Given** una plantilla procesada, **When** el investigador mira un campo rellenado, **Then** ve el valor, el nivel de confianza, la cita textual literal y el segundo en que se dijo.
3. **Given** que el audio no contiene información para un campo, **When** se muestra la plantilla, **Then** ese campo aparece vacío marcado como "sin evidencia", nunca con un valor inventado.
4. **Given** un archivo que no es audio o que supera el tamaño permitido, **When** el investigador intenta subirlo, **Then** recibe un mensaje claro en español que explica el problema.

---

### User Story 2 - Verificar y corregir los campos, priorizando los de baja confianza (Priority: P2)

El investigador revisa la plantilla rellenada. Los campos de confianza baja o media quedan destacados para revisión. Para verificar un campo, usa la cita y el segundo indicado (puede reproducir el audio desde ese punto) sin volver a escuchar todo. Puede confirmar el valor, editarlo o rechazarlo. Ningún campo se considera cierto hasta que el investigador lo confirma o edita.

**Why this priority**: Garantiza que la persona decide y reduce el riesgo de error; es lo que vuelve confiable el resultado de la IA.

**Independent Test**: Con una plantilla ya rellenada, filtrar los campos por revisar, reproducir el audio desde el segundo de uno, editar su valor y confirmar otro; verificar que los estados se conservan al recargar.

**Acceptance Scenarios**:

1. **Given** una plantilla procesada, **When** el investigador la abre, **Then** los campos de confianza baja y media se destacan visualmente y puede filtrarlos.
2. **Given** un campo con cita y segundo, **When** el investigador selecciona la verificación, **Then** el audio se reproduce desde ese segundo.
3. **Given** un campo propuesto, **When** el investigador lo confirma, lo edita o lo rechaza, **Then** el campo cambia de estado (confirmado, editado, rechazado) y el cambio se conserva.
4. **Given** un campo editado manualmente, **When** se muestra, **Then** conserva visible la cita original propuesta y queda marcado como editado por el investigador.

---

### User Story 3 - Exportar el acta (Priority: P3)

Una vez revisada la plantilla, el investigador exporta el acta en formato Word o PDF para subirla después a la plataforma de Colpensiones.

**Why this priority**: Cierra el flujo de punta a punta y entrega el producto final, pero depende de las historias anteriores.

**Independent Test**: Con una plantilla revisada, exportar a Word y a PDF; verificar que los archivos contienen los valores finales de todos los campos.

**Acceptance Scenarios**:

1. **Given** una plantilla revisada, **When** el investigador exporta a Word o PDF, **Then** descarga un archivo con los valores vigentes (confirmados o editados) de cada campo; los campos propuestos sin confirmar quedan vacíos.
2. **Given** campos aún sin confirmar o sin evidencia, **When** el investigador exporta, **Then** el sistema le advierte cuántos quedan pendientes y le permite volver a revisar o exportar de todas formas; en ese caso los valores sin confirmar se incluyen marcados como "(sin confirmar)".
3. **Given** un campo rechazado, **When** se exporta, **Then** aparece vacío en el acta.

---

### Edge Cases

- Audio con ruido, voces superpuestas o baja calidad: los campos afectados deben salir con confianza baja o sin evidencia, no con valores forzados.
- Audio más corto de 2 minutos o más largo de 10: el sistema lo procesa si está dentro del límite técnico permitido; si lo excede, informa el límite.
- Fallo durante la transcripción o la extracción: el investigador ve un error comprensible y puede reintentar sin volver a subir el archivo.
- La misma información aparece varias veces en el audio con valores distintos (por ejemplo, dos fechas): se muestra el valor más sustentado y la ambigüedad se refleja en confianza media o baja.
- El investigador cierra la página durante el procesamiento: al volver puede recuperar el resultado.
- Audio con más de una persona hablando: la cita se muestra tal como fue transcrita, sin atribuir identidades no certificadas.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST permitir al investigador subir un archivo de audio de una entrevista desde una página web pública.
- **FR-002**: El sistema MUST ofrecer al menos una plantilla predeterminada de acta y permitir elegirla antes del procesamiento.
- **FR-003**: El sistema MUST transcribir el audio en español de Colombia, conservando la marca de tiempo de cada fragmento.
- **FR-004**: El sistema MUST proponer un valor para cada campo de la plantilla a partir de la transcripción.
- **FR-005**: Para cada campo con valor, el sistema MUST mostrar una cita textual literal contenida en la transcripción y el segundo en que fue dicha.
- **FR-006**: El sistema MUST rechazar y no mostrar valores cuya cita no exista literalmente en la transcripción.
- **FR-007**: El sistema MUST asignar a cada campo un nivel de confianza (alta, media o baja).
- **FR-008**: El sistema MUST dejar vacío, marcado como "sin evidencia", todo campo sin sustento en el audio.
- **FR-009**: El sistema MUST destacar y permitir filtrar los campos de confianza baja o media para revisión.
- **FR-010**: El sistema MUST permitir reproducir el audio desde el segundo asociado a cada campo.
- **FR-011**: El sistema MUST permitir al investigador confirmar, editar o rechazar cada campo, y conservar el estado de cada uno (propuesto, confirmado, editado, rechazado).
- **FR-012**: El sistema MUST tratar todo valor generado por IA como propuesto hasta que el investigador lo confirme o edite.
- **FR-013**: El sistema MUST permitir exportar el acta en formato Word y en PDF con los valores vigentes.
- **FR-014**: El sistema MUST advertir en la exportación sobre campos sin confirmar o sin evidencia.
- **FR-015**: El sistema MUST mostrar el avance del procesamiento y permitir recuperar el resultado si el investigador regresa después.
- **FR-016**: Toda la interfaz y los mensajes MUST estar en español.
- **FR-017**: El sistema MUST validar el archivo subido (tipo y tamaño) e informar errores claros.
- **FR-018**: El sistema MUST NOT incluir audios reales de entrevistas en el repositorio; la demostración usa audio sintético.

### Key Entities

- **Entrevista**: audio subido por el investigador; tiene estado de procesamiento, duración y la plantilla elegida.
- **Transcripción**: texto de la entrevista dividido en fragmentos, cada uno con su marca de tiempo de inicio y fin.
- **Plantilla**: definición de un acta con su lista de campos (nombre, descripción de lo que se espera).
- **Campo extraído**: valor propuesto para un campo de la plantilla, con nivel de confianza, cita textual, segundo de la cita y estado de revisión (propuesto, confirmado, editado, rechazado).
- **Acta**: resultado de la plantilla revisada, exportable a Word o PDF.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Una entrevista de hasta 10 minutos produce su plantilla rellenada en menos de 5 minutos desde que se sube.
- **SC-002**: El 100 % de los campos con valor muestran una cita textual y un segundo verificables; ninguno aparece sin fuente.
- **SC-003**: El 100 % de los campos de confianza baja o media quedan marcados para revisión.
- **SC-004**: Un investigador puede verificar un campo (ver cita y escuchar desde su segundo) en menos de 15 segundos.
- **SC-005**: Un investigador sin formación técnica completa el flujo (subir, revisar, exportar) en su primer intento sin ayuda, en al menos 4 de cada 5 pruebas.
- **SC-006**: El tiempo de diligenciar el acta de una entrevista baja de horas de escucha y transcripción manual a menos de 20 minutos entre procesamiento y revisión.
- **SC-007**: La demo completa funciona de extremo a extremo desde una dirección web pública con audio sintético.

## Assumptions

- Los usuarios son investigadores de pensiones con perfil no técnico, con conexión estable a internet.
- Cada caso tiene 6 o 7 entrevistas de 2 a 10 minutos; se procesa una entrevista por vez (no hay vista de caso con varias entrevistas en el MVP).
- El MVP incluye una o pocas plantillas predeterminadas, definidas por el equipo; la creación de plantillas por el usuario queda fuera.
- No hay autenticación ni roles en el MVP; la página es pública para efectos de la demo y usa solo audio sintético, sin datos reales.
- Las entrevistas son de una sola voz o conversación simple; la separación de hablantes no es obligatoria.
- Formatos de audio comunes (por ejemplo MP3, WAV, M4A) son suficientes.
- Fuera de alcance: integración con Colpensiones, gestión avanzada de usuarios y roles, video, idiomas distintos del español.
- La exportación genera un archivo descargable; la subida a Colpensiones la hace el investigador manualmente.
- Se aplican los principios de la constitución del proyecto: trazabilidad de la evidencia, decisión humana, español de Colombia y sin datos sensibles en el repositorio.
