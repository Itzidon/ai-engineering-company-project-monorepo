# Recepción de solicitudes de Brasaland · Parte 1

Camila Ospina coordina el ticket. Cada usuario autenticado consulta sus propias solicitudes. Configurar DATABASE_URL con postgresql+psycopg y permisos de creación de tablas en Supabase. El arranque de services.api.main registra los modelos y usa create_db_and_tables existente. Conservar data/raw en almacenamiento persistente accesible para la API.

## Demostración

1. Arrancar la API desde la raíz con uv run uvicorn services.api.main:app --reload y el backoffice con npm run dev desde uis/backoffice. Iniciar sesión en /rfps.
2. Subir individualmente los tres PDF de la carpeta rfp-requests/brasaland del briefing. Observar en la pestaña Red el POST /api/rfps (multipart file, 202, analizando) y el GET /api/rfps o GET /api/rfps/{ticket_id}. La interfaz consulta los últimos 20 cada 1,8 s mientras hay actividad.
3. Sunset Bay Resorts, LLC debe devolver analisis_completo, Florida, tres resorts, USD 60.000–75.000 de valor anual estimado, fecha límite 2 de septiembre de 2026 y cuatro contactos. Consultar a Jake Morrison sobre el menú de autor. La aprobación de CEO pertenece a la Parte 3.
4. Andes Tech Solutions debe devolver analisis_completo, Medellín, unas 220 personas, un año tentativo y tres áreas sin Training. Presupuesto por confirmar. Conservar el plazo relativo sin inventar el año.
5. Franquicias debe devolver descartado con motivo, sin secciones ni entrega a Parte 2.
6. Comprobar en Supabase con SELECT ticket_id, status, updated_at FROM rfp_ticket ORDER BY created_at DESC LIMIT 3 y SELECT ticket_id, department_id, contact, key_aspects FROM rfp_department_section. Ver metadatos en rfp_metadata.fields por rfp_id.

## Decisiones y límites

- pypdf extrae texto por página. Se crea Markdown en memoria con encabezados de nivel 2 antes de cualquier agente. Se pierde formato de tablas complejas. Sin OCR. Solo PDF con texto hasta 10 MiB.
- Grafo LangGraph independiente con agentes deterministas por reglas ES/EN, sin llamadas a modelos externos. Se exige servicio B2B, intención y alcance. No es obligatorio un presupuesto. Las expresiones no cubren todas las redacciones. Marketing revisa los descartes dudosos y puede solicitar una versión aclarada. Un área desconocida no crea un responsable nuevo.
- Send reparte únicamente metadatos y extractos seleccionados. Se conservan evidencias y datos ausentes en open_questions. Ante contradicciones se mantienen las fuentes para revisión de Marketing, sin arbitraje automático en esta fase. El sintetizador comprueba la lista de áreas y consolida una tarea por contacto.
- La legibilidad usa palabras por oración y una aproximación de Flesch-Kincaid con grupos vocálicos. No está calibrada para español. Tokens estimados por longitud / 4. No son costes reales.
- BackgroundTasks se ejecuta en el proceso existente. PostgreSQL conserva el ticket antes de responder. La escritura de resultados y estado final es atómica. Un error técnico mantiene analizando con error visible. POST /api/rfps/{ticket_id}/retry permite reintentar tras un error o 10 minutos sin actualización. El identificador de intento y bloqueo de fila impiden que un intento anterior sobrescriba el nuevo.
- Parte 2 consume rfp_ticket.handoff solo con analisis_completo. Contiene ticket_id, metadata, summary y workstreams con department_id, contact y key_aspects (task, evidence, open_questions). No releer PDF.

## Modo opcional con modelo

Por defecto RFP_MODE=rules conserva el procesamiento local. Para probar con datos autorizados, define OPENAI_API_KEY como secreto y arranca la API con RFP_MODE=openai. RFP_MODEL permite elegir un modelo con salidas estructuradas (por defecto gpt-4o-mini). Se envía el texto a OpenAI y se generan cargos. Prueba con los PDF del curso. No adjuntes credenciales ni documentos confidenciales al PR.

El clasificador y el orquestador leen Markdown. Cada área recibe metadatos limitados y líneas seleccionadas. El sintetizador recibe las secciones y señala conflictos a Marketing. Los contactos, la identidad del ticket, las métricas y los extractos se resuelven localmente. El filtro de dígitos en texto generado no garantiza exactitud semántica. Los fallos del proveedor usan el mecanismo existente de error y reintento sin simular un descarte ni cambiar silenciosamente a reglas.

Pruebas locales con RFP_MODE=rules y RFP_SAMPLES apuntando a los tres PDF oficiales. Ejecuta uv run python -m pytest -o addopts= -q tests/pipelines/test_rfp.py tests/pipelines/test_rfp_model.py. Las pruebas del modo OpenAI simulan respuestas. Para validar el proveedor real, sube un PDF válido nuevo desde /rfps y verifica la etiqueta de OpenAI, las fuentes y las tareas. Los tickets anteriores mantienen su resultado original.
