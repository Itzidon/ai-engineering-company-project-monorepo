# Brasaland — Secure AI Integration Practices

## Project information

- Author: Itziar Dondiz
- Company: Brasaland Digital
- Framework: NIST CSF 2.0
- Environment: GitHub Codespaces and Docker
- Baseline commit: 78eca0f
- Assessment status: Prepared for technical review

## 1. AI systems inventory

Itziar Dondiz maintains the assessment and its test evidence for this submission.
The team listed for each component is the proposed operational owner.
The tech lead should confirm the team or record a replacement before sign-off.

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

### Decision by operation

| Operation | Evidence on this branch | Required before enabling writes |
|---|---|---|
| Bulk campaigns | No campaign sender identified. An unintended send could reach many customers. | Marketing must review the final audience and message. Cancellation must send nothing. |
| Supplier purchases | The inventory orders view lists stock movements. No purchase execution path or approved threshold was identified. An unintended purchase could commit funds. | Procurement must define the threshold. Require approval above it and test below, at and above the boundary. |
| Brasa Points | No balance mutation path identified. Incorrect adjustments could change customer benefits. | Customer Operations must confirm the account, amount and reason before an adjustment or cancellation. |
| Supplier status | The backoffice asks for confirmation before submitting a change. Both supplier route prefixes require authentication. | Verify server-side permissions and approval for the specific change. Authentication alone cannot establish consent. |

The [MCP policy](../../services/agent/tool_policy.py) permits incident and inventory reads only.
[Regression tests](tests/test_sensitive_actions.py) check representative action names with and without a caller-supplied confirmation flag.
Denying a tool call prevents an agent write. It does not demonstrate human approval in a separate business application.
For every future write path, test cancellation, missing approval, unauthorized users and an approved request against the actual handler.

### Credential review

At commit `01b0cfe`, the source review covered 194 tracked code and configuration files.
A targeted literal and environment-variable check covered the 153 paths without "test" in the path.
No live credential was confirmed by this check. Examples of verified sources follow.

| Consumer | Source |
|---|---|
| [RAG](../../data/process/rag.py) | Environment variable `RAG_API_KEY` |
| [API signing](../../services/api/auth/security.py) | `JWT_SECRET_KEY` from the environment, required |
| [MCP backend](../../mcps/brasaland/backend.py) | Environment variable `MCP_BACKEND_PASSWORD` |
| [MCP clients](../../infra/mcp/brasaland-realm.json) | Four environment placeholders supplied through [Compose](../../docker-compose.mcp.yml) |

This targeted review cannot certify all secrets. Before release, review test fixtures, artifacts, deployment settings and repository history with redacted output. Rotate any exposed credential at the issuer.

## 7. Integration status

The inventory includes implemented components,
separate feature branches and business integrations
identified in the company briefing.

PRs #18 through #25 require integration review.
Inventory inclusion does not establish deployment
or security compliance.

## 8. Reference

[Official Brasaland briefing](https://github.com/4GeeksAcademy/ai-engineering-syllabus/blob/main/content/contexts/cybersecurity-analysis/brasaland-BRIEFING.md)

## 9. NIST CSF 2.0 assessment

| Function | Priority | Action and acceptance evidence |
|---|---|---|
| Govern | P0 | Record an accepted operational owner for each of the 15 entries. |
| Identify | P0 | Match each entry to a deployed revision or label it pending integration. |
| Protect | P0 | Keep writes disabled for the agent and verify approval at each sensitive business handler before enabling it. |
| Detect | P1 | Trigger a test denial and verify the alert contains a reason without customer data. |
| Respond | P2 | Rehearse a credential exposure and record the time to revoke the test credential. |
| Recover | P2 | Restore an isolated backup and record integrity and regression results. |

### GOVERN (GV)

Brasaland must establish accountability for AI security
across engineering, operations and business teams.

- Assign an accountable owner to every AI integration.
- Review third-party security and privacy agreements.
- Require technical review before production deployment.
- Document acceptable AI usage and approval policies.
- Review security risks after significant system changes.

Status: Partially addressed.
Proposed owners require formal approval.

### IDENTIFY (ID)

The assessment identifies 15 components and 10
external input categories across the business.

Priority risks include:

- Direct and indirect prompt injection.
- Unauthorized agent actions.
- Sensitive information disclosure.
- Excessive MCP tool permissions.
- Uncontrolled API consumption.
- Compromised knowledge base documents.
- Unauthorized changes to supplier records.

Status: Initial inventory completed.
Deployment and integration verification remain pending.

### PROTECT (PR)

Controls implemented in this feature branch include:

- Structured AI input validation.
- Request rate limiting for the agent endpoint.
- Direct prompt injection safeguards.
- Untrusted RAG content handling.
- MCP tool validation and restricted operations.
- Human confirmation for supplier status changes.
- Privacy-preserving execution traces.

Browser tests validate supplier confirmation using
simulated authentication and supplier API responses.

Backend authorization and production enforcement
require independent verification.

Status: Partially implemented and tested.

### DETECT (DE)

Agent decision auditing supports investigation of
execution paths and security-related decisions.

Recommended monitoring includes:

- Repeated rejected AI requests.
- Unusual authentication failures.
- Unauthorized MCP operations.
- Unexpected agent execution patterns.
- Suspicious access to sensitive information.
- Rate-limit violations.

Logs must avoid raw credentials and unnecessary
personal information.

Status: Decision auditing implemented.
Centralized monitoring and alerting remain pending.

### RESPOND (RS)

Proposed incident response procedure:

1. Identify and classify the security incident.
2. Restrict affected integrations and agent tools.
3. Revoke compromised credentials when applicable.
4. Preserve relevant sanitized audit evidence.
5. Notify security and responsible business owners.
6. Assess affected data and notification obligations.
7. Document root cause and corrective actions.

Status: Proposed procedure.
Operational validation remains pending.

### RECOVER (RC)

Proposed recovery procedure:

1. Restore the last verified application version.
2. Restore affected data from validated backups.
3. Validate knowledge base integrity.
4. Rotate compromised credentials.
5. Execute security and regression tests.
6. Obtain approval before restoring affected services.
7. Monitor the restored environment.
8. Update safeguards based on lessons learned.

Status: Proposed procedure.
Recovery exercises remain pending.

Reference:
[NIST Cybersecurity Framework 2.0](https://doi.org/10.6028/NIST.CSWP.29)

## 10. AI security risk assessment

Risk priorities are qualitative estimates based on
potential business impact and likelihood of exposure.

| ID | Risk | Priority | Mitigation | Proposed owner |
|---|---|---|---|---|
| R01 | Direct prompt injection | High | Input validation and guardrails | AI Engineering |
| R02 | Indirect prompt injection | High | Untrusted content isolation | AI Security |
| R03 | Sensitive data disclosure | Critical | Data minimization and access control | Security |
| R04 | Unauthorized MCP operations | Critical | Tool allowlisting and authorization | Backend Engineering |
| R05 | Excessive API consumption | Medium | Rate limiting and monitoring | Platform Engineering |
| R06 | Unauthorized supplier changes | High | Human confirmation and backend authorization | Procurement |
| R07 | Knowledge base poisoning | High | Document approval and integrity checks | AI Engineering |
| R08 | Credential exposure | Critical | Secret management and rotation | Security |
| R09 | Unauthorized Brasa Points changes | Critical | Approval and transaction auditing | Customer Operations |
| R10 | Unauthorized marketing campaigns | High | Human approval before distribution | Marketing |
| R11 | Unauthorized supplier orders | Critical | Threshold-based approval | Procurement |
| R12 | Insufficient auditability | High | Decision logging and monitoring | AI Security |

## 11. Remediation roadmap

### P0 - Before production deployment

- Verify server-side authorization for sensitive actions.
- Review credential storage and secret exposure.
- Verify MCP permissions and user scope enforcement.
- Validate human approval for irreversible operations.
- Review sensitive data transmitted to external providers.

### P1 - Short-term improvements

- Implement centralized security monitoring.
- Extend adversarial regression testing.
- Validate knowledge base document integrity.
- Introduce distributed rate limiting where required.
- Review session isolation and conversation memory.

### P2 - Continuous improvement

- Schedule periodic security assessments.
- Conduct incident response exercises.
- Validate backup restoration procedures.
- Review provider agreements and security policies.
- Maintain the AI system inventory.

## 12. Residual risks and limitations

The implemented safeguards reduce selected risks
but do not guarantee complete protection.

Known limitations include:

- Prompt injection detection cannot cover every input.
- Local rate limiting does not provide global enforcement
  across multiple application instances.
- Browser tests use simulated authentication and APIs.
- Client-side confirmation requires complementary
  server-side authorization.
- Third-party contractual controls remain unverified.
- Production monitoring and disaster recovery require
  operational validation.
- Separate feature branches require integration testing.

The assessment must be reviewed before production release.

## 13. Security testing and evidence

Automated tests were executed during development.

| Test category | Passed | Result |
|---|---:|---|
| Python test suite | 70 | PASS |
| Frontend regression tests | 80 | PASS |
| Playwright browser tests | 3 | PASS |

### Browser verification

Human confirmation was tested at three viewport widths:

- Desktop: 1440px.
- Mobile: 390px.
- Small mobile: 320px.

The tests verify that:

- Cancelling a confirmation prevents the simulated update.
- Accepting a confirmation changes supplier status.
- Reactivation requires confirmation.
- The interface reflects the updated status.

Authentication and API responses were simulated.
These results do not establish production authorization.

### Additional read-only policy check

Run from the repository root with Python 3.

    python -B -m unittest discover -s docs/nist/tests -p test_sensitive_actions.py -v

Six tests passed in isolation against the policy at `01b0cfe`.
Five cases deny writes and one checks both permitted reads. No network calls or live transactions are involved.
This run is separate from the earlier test totals.

### Evidence

- [Test evidence directory](./evidence/)
- [Frontend regression](./evidence/10-frontend-regression.txt)
- [Browser confirmation](./evidence/11-browser-confirmation.txt)

## 14. Data protection and regulatory considerations

### Colombia - Law 1581 of 2012

Brasaland should establish controls for:

- Lawful and transparent personal data processing.
- Prior and informed authorization where required.
- Restricted access to personal information.
- Confidentiality and security safeguards.
- Data subject rights management.
- International data transfer assessments.
- Security incident reporting obligations.

Official reference:
[Law 1581 of 2012](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=49981)

### Florida - Florida Information Protection Act

Brasaland should implement reasonable security measures
for protected personal information.

Incident response procedures must address applicable
notification requirements under Florida Statute 501.171.

- Assess whether a qualifying breach has occurred.
- Notify affected individuals when legally required.
- Address the general 30-day notification deadline
  following determination or reason to believe a breach
  occurred, subject to statutory exceptions.
- Notify the Department of Legal Affairs when a covered
  breach affects 500 or more individuals in Florida.
- Preserve investigation and notification records.

Official reference:
[Florida Statute 501.171](https://www.flsenate.gov/Laws/Statutes/2025/501.171)

### AI-specific privacy requirements

- Minimize personal data submitted to language models.
- Exclude credentials from prompts and execution traces.
- Restrict access to conversation memory.
- Review external provider data retention.
- Define retention and deletion procedures.
- Review cross-border processing before deployment.

Legal applicability and compliance require formal review.
This assessment does not constitute legal certification.

## 15. Conclusions and recommendations

This assessment applies the six functions of the
NIST Cybersecurity Framework 2.0 to Brasaland's
AI integrations and supporting systems.

The implementation introduces:

- AI input validation and request rate limiting.
- Direct and indirect prompt injection safeguards.
- Agent decision auditing and privacy protections.
- MCP tool validation and restricted operations.
- Human confirmation for supplier status changes.

Automated testing recorded 70 passing Python tests,
80 passing frontend tests and 3 passing browser tests.

The assessment identifies 12 security risks and
defines a prioritized remediation roadmap.

### Final assessment

The implemented controls provide a foundation for
safer AI integration across Brasaland.

Production readiness remains subject to:

- Independent technical review.
- Backend authorization verification.
- Integration testing across feature branches.
- Privacy and regulatory review.
- Operational incident response validation.
- Recovery and backup testing.

### Approval status

- Development implementation: Partial.
- Automated testing: Passed for the tested scope.
- Security documentation: Prepared for review.
- Technical approval: Pending.
- Production authorization: Pending.

This assessment does not constitute a formal
security certification or regulatory approval.
