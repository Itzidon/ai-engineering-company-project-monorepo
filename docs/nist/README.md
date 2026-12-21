# Brasaland — Secure AI Integration Practices

## Project information

- Author: Itziar Dondiz
- Company: Brasaland Digital
- Framework: NIST CSF 2.0
- Environment: GitHub Codespaces and Docker
- Baseline commit: 78eca0f
- Assessment status: In progress

## 1. AI systems inventory

| Component | Proposed owner | Main responsibility |
|---|---|---|
| Manager Support Agent | AI Engineering | Operational assistance |
| Training RAG Assistant | AI Engineering | Knowledge retrieval |
| MCP Incident Manager | Backend Engineering | Incident queries |
| MCP Inventory | Inventory Team | Inventory queries |
| Agent Memory | AI Engineering | Conversation state |
| Agent Guardrails | AI Security | Input and output protection |
| Real-time SSE Dashboard | Operations | Ticket notifications |
| WebSocket Chat | AI Engineering | Streaming responses |
| Supplier Order Suggestions | Procurement | Purchase recommendations |
| Sales Prediction | Data Science | Demand forecasting |
| RFP Intake | Commercial Operations | Request processing |
| RFP Response Generation | AI Engineering | Proposal generation |
| RFP Human Approval | Commercial Management | Approval decisions |
| POS Integration | Backend Engineering | Payment integration |
| Brasa Points | Customer Operations | Loyalty management |

## 2. External input inventory

| Entry point | External input | Required protection |
|---|---|---|
| POST /agent/query | Manager questions | Validation and guardrails |
| POST /knowledge/query | Knowledge questions | Validation and prompt separation |
| RAG retrieval | Retrieved documents | Untrusted content isolation |
| RAG ingestion | Knowledge base files | Document integrity |
| MCP incident tools | Incident records | Structured validation |
| MCP inventory tools | Inventory records | Least privilege |
| Agent memory | Previous conversations | Isolation and minimization |
| RFP intake | Customer documents | Content validation |
| WebSocket chat | User messages | Authentication and rate limiting |
| Supplier workflow | Sales and inventory data | Human authorization |

## 3. Verified source references

- services/agent/routes.py
- services/agent/graph.py
- services/agent/ticket_nodes.py
- services/agent/inventory_nodes.py
- services/routers/knowledge.py
- data/pipelines/rag.py
- data/process/rag.py

## 4. Third-party responsibilities

| Dependency | Brasaland responsibility | Provider responsibility |
|---|---|---|
| LLM API | Data minimization and access control | Hosted model infrastructure |
| Embedding API | Approved input selection | Embedding service |
| Vector database | Collection permissions and data governance | Managed infrastructure if applicable |
| Email provider | Recipient authorization and secret management | Message delivery infrastructure |

Provider responsibilities require contractual verification.
Brasaland retains responsibility for application controls.

## 5. Sensitive data

- Brasa Points customer information.
- Payment data and POS credentials.
- Employee payroll and contracts.
- Supplier information.
- API keys and authentication tokens.
- Confidential business documents.

## 6. Human confirmation requirements

- Mass marketing campaigns and notifications.
- Supplier orders exceeding the approved threshold.
- Brasa Points adjustments or cancellations.
- Supplier deactivation and status changes.

Implementation and enforcement require verification.

## 7. Integration status

The inventory includes implemented components,
separate feature branches and business integrations
identified in the company briefing.

PRs #18 through #25 require integration review.
Inventory inclusion does not establish deployment
or security compliance.

## 8. Reference

[Official Brasaland briefing](https://github.com/4GeeksAcademy/ai-engineering-syllabus/blob/main/content/contexts/cybersecurity-analysis/brasaland-BRIEFING.md)
