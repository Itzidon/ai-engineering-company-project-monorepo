# Memoria y Auto-mejora — Brasaland — MEM-092

## Arquitectura

Memoria episódica persistente mediante SQLite, integrada en
el agente existente de LangGraph, compatible con RAG y MCP.

Se elige SQLite por el volumen reducido y la estructura de
los hechos operativos. No se requiere una base vectorial
adicional, knowledge graph, fine-tuning ni arquitectura multiagente.

## Política de memoria

Se permiten correcciones operativas recurrentes por local,
horarios, entregas de proveedores, excepciones a procedimientos,
escalaciones recurrentes resueltas y preferencias de comunicación.

Se bloquean datos personales de clientes, nóminas,
compensaciones, credenciales y consultas puntuales.

## Consentimiento y auditoría

- Autoevaluación mediante extracción explícita y modelo de lenguaje.
- Propuesta al usuario antes de escribir en memoria persistente.
- Clasificación explícita de aprobación, rechazo, edición o descarte.
- Una edición requiere una nueva confirmación.
- Ante ambigüedad o errores se descarta la propuesta.
- Registro de usuario, conversación, propuesta, decisión y fecha.
- Aislamiento entre gerentes y entre conversaciones pendientes.
- La auditoría conserva el hecho propuesto, no el mensaje completo.

## Consolidación y limpieza

- Caducidad de recuerdos: 90 días.
- Caducidad de propuestas: 24 horas.
- Máximo de 100 recuerdos activos por gerente.
- Consolidación por localización, categoría y asunto.
- Detección de duplicados.
- Limpieza de registros activos caducados.
- Conservación independiente del historial de auditoría.

## Protección frente al envenenamiento

Validación de categorías, evidencia literal, confirmación
explícita y aislamiento por usuario autenticado.

Los recuerdos se presentan como información aportada por
el gerente, no como hechos verificados independientemente.
No modifican las fuentes oficiales de RAG ni MCP.

## Uso del endpoint

POST /agent/query

Requiere JWT de gerente o administrador si se habilita memoria.

Ejemplo JSON:

{
  "question": "El proveedor de vegetales de Medellín entrega los miércoles.",
  "memory_enabled": true,
  "language": "es",
  "conversation_id": "demo-brasaland-01"
}

Responder "Sí, guárdalo" con el mismo conversation_id.
Una nueva conversación puede recuperar los recuerdos
aprobados por el mismo gerente.

Las consultas anteriores sin memoria mantienen su funcionamiento.

## Validación

Las pruebas incluyen aprobación, rechazo, edición, ambigüedad,
persistencia, aislamiento, caducidad, límites, deduplicación,
autenticación y minimización de datos.

Evidencia: final-tests.txt.

Las pruebas automatizadas simulan el modelo cuando corresponde.

## Limitaciones

La detección de datos sensibles por reglas y modelo no es
infalible. En producción se requerirían controles adicionales,
gobernanza y una política independiente de retención de auditoría.

La recuperación añade los recuerdos relevantes a la respuesta,
identificándolos como información no verificada.
