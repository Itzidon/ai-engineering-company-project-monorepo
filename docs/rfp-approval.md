# Aprobación y cierre de propuestas de Brasaland

Desde la raíz, ejecuta `uv run python -m pytest -o addopts= -qs tests/pipelines/test_rfp_approval.py`. Los PDF de prueba son las muestras 1 y 2 de [4Geeks](https://github.com/4GeeksAcademy/ai-engineering-syllabus/tree/main/content/contexts/09-agentic-workflows/rfp-requests/brasaland). Nunca se cargan como tickets de producción. Las cifras del test son simuladas.

## Backoffice

Con DATABASE_URL, JWT_SECRET_KEY y el almacenamiento de autenticación habituales, ejecuta en una terminal privada:

```bash
uv run python -m scripts.rfp_accounts
source ~/.brasaland/firmas.env
RFP_MODE=rules RFP_RESPONSE_MODE=rules uv run uvicorn services.api.main:app --host 0.0.0.0 --port 8000
```

Asigna cuentas activas distintas y verificadas a Camila, Felipe, Lucía, Jake y Mariana. También puedes configurar RFP_ID_MARKETING, RFP_ID_OPERACIONES, RFP_ID_PROCUREMENT, RFP_ID_TRAINING y RFP_ID_CEO directamente en el servidor. No compartas la lista de cuentas. Sin asignación válida no se concede firma.

Desde uis/backoffice ejecuta npm run dev. En /rfps sube el PDF, espera el análisis y pulsa Generar borrador. Camila confirma importes anuales en ambas monedas, fuente y coste y precio en USD para la misma unidad si participan Operaciones y Procurement. El presupuesto de una RFP por sí solo no confirma una tarifa. La aplicación confía en la verificación humana de esas cifras. Actualiza la bandeja al cambiar de cuenta. Cada responsable puede aprobar, rechazar o solicitar cambios. Al devolver una sección se exige motivo y su responsable debe editarla y volver a evaluarla. Hasta tres correcciones por sección y tres versiones económicas. Agotar el límite mantiene el cierre bloqueado para revisión manual. Modificar condiciones económicas invalida todas las firmas.

## Arbitraje y almacenamiento

El nodo arbitration compara coste y precio (cost-vs-feasibility, Camila), lee setup-sla-breach del evaluador (Felipe y escalado a Camila) y controla ceo-threshold (Mariana si la oferta o la estimación de la Parte 2 supera 50.000 USD al año). La CEO puede devolver la propuesta a Marketing. Las firmas se reanudan con Command(resume=...) desde el checkpoint de la sección. Cada versión tiene un thread_id por ticket, departamento y token. La fila se bloquea durante cada actualización, nunca durante la espera humana.

PostgreSQL guarda handoff.approval con decisiones, trazas de la Parte 3 y documento Markdown descargable. La traza contiene datos comerciales. Restringe el acceso. El SqliteSaver usa ~/.brasaland/rfp.sqlite o RFP_CHECKPOINT. Usa una instancia con volumen persistente, protege el archivo y respalda ambos almacenes. No se envían documentos a clientes.

Para verificar PostgreSQL usa una base de pruebas con permisos para crear esquemas y ejecuta RFP_TEST_POSTGRES=1 uv run python -m pytest -o addopts= -qs tests/pipelines/test_rfp_approval.py::test_pdf_upload_to_document. Se crea un esquema temporal aleatorio y se elimina al finalizar.
