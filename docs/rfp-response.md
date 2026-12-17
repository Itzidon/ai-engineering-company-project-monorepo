# Hito 9 · Generación y evaluación de respuestas (2/3)

Esta rama depende de la Parte 1 (PR #20). El mismo backoffice permite generar un borrador para cada ticket propio con análisis completo. Un usuario autenticado envía POST /api/rfps/{ticket_id}/response sin cuerpo. El servidor lee el handoff almacenado y bloquea la fila para evitar dos ejecuciones. Responde 202 y procesa la solicitud en segundo plano. Los tickets descartados, ya procesados o sin datos suficientes devuelven 409. GET /api/rfps/{ticket_id} devuelve el progreso. El PDF original no participa.

## Prueba local

Desde la raíz, ejecuta las pruebas con las dependencias de la Parte 1.

    uv run python -m pytest -o addopts= -q tests/pipelines/test_rfp_response*.py

Para probar en la interfaz, configura DATABASE_URL y la autenticación existentes. Ejecuta en dos terminales:

    uv run uvicorn services.api.main:app --host 0.0.0.0 --port 8000 --reload

    cd uis/backoffice
    npm run dev

En /rfps, inicia sesión con la misma cuenta que subió la RFP y selecciona Generar borrador. Comprueba las tareas, los intentos y la evaluación desplegable. Sunset Bay debe incluir cuatro secciones y la indicación de revisión de la CEO. Andes Tech debe tener tres secciones. Una consulta descartada carece de botón. La duplicación de un ticket en la Parte 1 permite conservar uno de los dos para repetir la demo.

## Persistencia y transición

El contrato de entrada requiere ticket_id, summary, metadata.departments_needed y workstreams con contacto y key_aspects. Las secciones usan su propia tarea y evidencias del resumen estructurado. Cada departamento ejecuta un grafo LangGraph independiente. Los tres evaluadores leen la sección en paralelo y devuelven resultados separados. Un único nodo reúne los resultados y entrega el feedback al generador correspondiente. El máximo es de tres intentos totales.

Se conserva la misma fila PostgreSQL rfp_ticket. El JSON handoff mantiene la Parte 1 y añade progress por departamento y part3 como entrega consolidada. No requiere migración. Cada sección en part3.sections incluye department_id, contact, draft_content, evaluation_results, iterations, status, needs_human_review y open_questions. Las escrituras breves toman un bloqueo de fila y validan el identificador de ejecución. Tras error técnico o 15 minutos sin actividad se permite reiniciar la generación completa.

El ticket pasa de generando_borrador a en_evaluación al comenzar las evaluaciones. La interfaz consulta el progreso hasta que existe part3. Si todo pasa, permanece en en_evaluación con part3 presente, pues el briefing reserva los siguientes estados para la Parte 3. Si se agotan intentos, la sección y el ticket muestran needs_human_review y se conserva la última versión. La Parte 3 debe comprobar el importe anual definitivo y las aprobaciones.

Consulta de control en PostgreSQL:

    SELECT ticket_id, status, handoff->'part3'->'sections' AS sections
    FROM rfp_ticket WHERE handoff->'part3' IS NOT NULL
    ORDER BY updated_at DESC LIMIT 5;

## Criterios y límites

- Legibilidad local de 0 a 100 basada en longitud media y máxima de las frases, umbral 70. Pertinencia por términos de área y datos del encargo. Son heurísticas y pueden perder sinónimos.
- Marketing, presente en toda propuesta, concentra los pilares, validez de 30 días y condición de CEO. Cada sección revisa el mínimo de 10 días hábiles, precios y competidores. La lista de competidores es configurable mediante RFP_COMPETITORS separado por comas. Las expresiones no cubren todas las formulaciones posibles.
- No hay tarifas ni tipo de cambio validados en la Parte 1. Los precios quedan pendientes en COP y USD y se rechazan precios numéricos sin respaldo. La estimación del cliente es una referencia. Si el intervalo anual explícito en USD supera 50.000 en su totalidad se señala la revisión de CEO. Un intervalo ambiguo queda por confirmar.
- Por defecto se usan generadores locales por área. RFP_RESPONSE_MODE=openai permite redactar el párrafo de cada área mediante la integración existente con OPENAI_API_KEY. RFP_RESPONSE_RAG=1 activa en ese modo la consulta de políticas al RAG existente. Utilizar solo con información autorizada y cuenta configurada. Puede generar cargos.

## Ejemplos reproducibles de Operaciones · Andes Tech

**Evaluación superada** (overall_pass=true)

> Para Andes Tech Solutions proponemos catering semanal en Medellín. Atenderemos a unas 220 personas por servicio. La duración prevista es de un año. Verificaremos la capacidad de cocina y el personal por turno. Planificaremos los turnos según la demanda. El coste por servicio incluirá montaje, transporte y horas de trabajo. El montaje y la entrega requieren al menos 10 días hábiles. Precio pendiente de cotización en COP y USD.

**Fallo inducido de cumplimiento** (overall_pass=false)

> Para Andes Tech Solutions proponemos catering semanal en Medellín. Atenderemos a unas 220 personas por servicio. La duración prevista es de un año. Verificaremos la capacidad de cocina y el personal por turno. Planificaremos los turnos según la demanda. El coste por servicio incluirá montaje, transporte y horas de trabajo. El montaje y la entrega requieren al menos 5 días hábiles. Precio pendiente de cotización en COP y USD.

El segundo ejemplo cambia el plazo a cinco días para probar la regla del briefing. El evaluador detecta setup-sla-breach y source-numbers. Feedback obtenido:

> Sustituye el plazo de montaje o entrega por al menos 10 días hábiles. Retira cifras sin respaldo en el alcance del ticket.

El test de reintentos comprueba tanto la corrección en el segundo intento como la conservación de una sección provisional tras tres intentos fallidos.
