# Brasaland — OWASP Top 10 Security Assessment

## 1. Executive Summary

- Author: Itziar Dondiz
- Company: Brasaland Digital
- Framework: OWASP Top 10:2021
- Environment: GitHub Codespaces and Docker
- Assessment status: In progress

### Assessment overview

Brasaland operates across 14 restaurant locations
in Colombia and Florida.

Security verification was conducted in an isolated
development environment using automated tests,
configuration reviews and container validation.

### Consolidated regression results

| Test suite | Passed |
|---|---:|
| OWASP security regression | 32 |
| Frontend Jest | 75 |
| Backend Pytest | 174 |
| Total across separate executions | 281 |

### Independent branch validation

| Component | Passed |
|---|---:|
| RFP human approval - PR #22 | 6 |
| Agent guardrails - PR #19 | 46 |
| Total independent executions | 52 |

Targeted regression reruns are excluded from totals.
Independent branches require integrated validation.

### Verified security improvements

- SEC-001: MCP least privilege.
- SEC-002: Redis network isolation.
- SEC-003: Agent trace data minimization.

### Outstanding requirements

- Completion of remaining OWASP assessments.
- Production environment verification.
- Integration of pending feature branches.
- Technical review of finding severity.
- Final technical approval.

The available evidence does not establish full
OWASP compliance or two critical vulnerabilities.

## 2. Scope and responsibilities

| Component | Responsible team |
|---|---|
| FastAPI backend | Backend Engineering |
| Customer website | Frontend Engineering |
| Backoffice | Frontend Engineering |
| Manager support agent | AI Engineering |
| RAG training assistant | AI Engineering |
| MCP integrations | Platform Engineering |
| SSE dashboard | Operations |
| WebSocket chat | AI Engineering |
| Supplier order pipeline | Procurement |
| POS and Brasa Points | Backend Engineering |

Components pending integration require additional
verification before final approval.

## 3. Assessment methodology

- Configuration review.
- Container runtime validation.
- Automated regression tests.
- Least privilege verification.
- Network isolation validation.
- Security evidence collection.

## 4. OWASP Top 10 Assessment Matrix

All categories are considered applicable for review.
Pending items require additional evidence.

| Category | Backend | Frontend | AI Agent |
|---|---|---|---|
| A01 Broken Access Control | [User authorization and HTTP 403 verified](evidence/29-backend-regression.txt). Other roles pending. | Partial: [Frontend authorization response handling](evidence/33-frontend-access-controls.txt). Role enforcement pending. | [Read-only agent scopes verified](evidence/16-mcp-permissions.txt). Runtime enforcement pending. |
| A02 Cryptographic Failures | [Docker environment exclusion rules verified](evidence/18-build-protection.txt). Secret management pending. | Pending: HTTPS validation | [MCP build exclusion policy reviewed](evidence/18-build-protection.txt). LLM secret storage pending. |
| A03 Injection | [Agent request validation verified](evidence/20-agent-validation-retry.txt). Injection review pending. | Pending: output encoding | Partial: [Agent guardrails tested separately in PR #19](evidence/31-agent-guardrails.txt). Integrated validation pending. |
| A04 Insecure Design | Partial: [RFP business rules tested independently](evidence/30-human-approval.txt). Actor authorization pending. | Pending: confirmation workflows | Partial: [RFP approval tested separately in PR #22](evidence/30-human-approval.txt). Integrated validation pending. |
| A05 Security Misconfiguration | [Redis isolation verified](evidence/11-redis-after.txt) | Partial: [Local Docker bindings verified](evidence/36-frontend-deployment.txt). Production deployment pending. | [MCP non-root execution verified](evidence/08-mcp-service.txt) |
| A06 Vulnerable and Outdated Components | [Python inventory](evidence/21-dependency-inventory.txt). Advisory review pending. | [Node inventory](evidence/21-dependency-inventory.txt). Advisory review pending. | [AI dependency inventory](evidence/21-dependency-inventory.txt). Advisory review pending. |
| A07 Identification and Authentication Failures | [Invalid and expired token rejection verified](evidence/29-backend-regression.txt). Session lifecycle pending. | [Expired session handling tested](evidence/28-frontend-tests.txt). Full lifecycle pending. | [HTTP 401 verified](evidence/09-mcp-authentication.txt) |
| A08 Software and Data Integrity Failures | [Python lockfile consistency verified](evidence/22-dependency-consistency.txt). Artifact integrity pending. | [Frontend manifest consistency verified](evidence/22-dependency-consistency.txt). Build integrity pending. | Partial: [Four source documents verified against Git](evidence/35-rag-document-integrity.txt). Production integrity pending. |
| A09 Security Logging and Monitoring Failures | Partial: [Backend logging controls verified](evidence/32-backend-security-controls.txt). Security event coverage and centralized monitoring pending. | [Safe error handling tested](evidence/28-frontend-tests.txt). Monitoring pending. | [Agent execution logging verified](evidence/23-agent-logging.txt). Tool-level monitoring pending. |
| A10 Server-Side Request Forgery | Pending: backend outbound request policy verification. | Pending: server-side frontend request validation. | Partial: [MCP configuration](tests/test_mcp_configuration.py), [tool contract](evidence/40-agent-tool-contract.txt) and [routing evidence](evidence/37-tool-routing.txt). Destination enforcement pending. |

## 5. Verified Security Improvements

### SEC-001 — MCP Least Privilege

- Category: A05.
- Initial state: UID 0.
- Remediation: USER 10001:10001.
- Runtime verification: PASS.
- Application initialization: PASS.
- Severity: See section 13.

[Before](evidence/04-mcp-before.txt)

[After](evidence/05-mcp-after.txt)

[Runtime verification](evidence/07-mcp-runtime-validation.txt)

### SEC-002 — Redis Network Isolation

- Category: A05.
- Initial state: host loopback port mapping.
- Remediation: removed host port publication.
- Internal connectivity: PASS.
- Published ports: None in isolated test.
- Severity: See section 13.

[Before](evidence/10-redis-before.txt)

[After](evidence/11-redis-after.txt)


### SEC-003 — Agent Trace Data Minimization

Category: A09 — Security Logging and Monitoring.
Source: services/agent/tracing.py

#### Initial state

Agent trace files persisted conversation content,
creating a potential privacy risk.

#### Remediation

Implemented an explicit allowlist of operational
metadata for JSON trace persistence.

Preserved metadata:

- Execution identifier.
- Timestamp.
- Execution status.
- Duration.
- Step count.
- Exception type when applicable.

Excluded content:

- Customer questions.
- Generated answers.
- Intermediate node outputs.
- Raw exception messages.

#### Verification

Five privacy regression tests passed using
synthetic data and mocked agent execution.

The application continues returning the expected
answer in the tested execution path.

Historical traces and other storage mechanisms
remain outside this specific verification.

#### Evidence

- [Before](evidence/24-privacy-before.txt)
- [After](evidence/25-privacy-after.txt)
- [Regression tests](evidence/26-privacy-regression.txt)
- [Test implementation](tests/test_trace_privacy.py)

## 6. Server Hardening

| Control | Laboratory result |
|---|---|
| Dedicated non-root user | Verified |
| SSH root login configuration | Verified |
| Directory permissions | Verified |
| Access restrictions | Verified |
| UFW policy simulation | Completed |
| Active IPv4 firewall rules | Verified in temporary container |

[Server hardening evidence](evidence/13-server-hardening.txt)

[Firewall simulation](evidence/14-firewall-dry-run.txt)

[Firewall runtime](evidence/15-firewall-runtime.txt)

## 7. OWASP Security Regression Testing

- Tests executed: 32.
- Tests passed: 32.
- Failures: 0.

[Automated test results](evidence/26-privacy-regression.txt)


### MCP Authorization Configuration — A01

The OAuth client configuration was validated against
infra/mcp/brasaland-realm.json.

| Client | Configured permissions |
|---|---|
| brasaland-agent | incidents:read, inventory:read |
| brasaland-ticket-manager | incidents:read, incidents:write |
| brasaland-inventory-viewer | inventory:read |
| brasaland-nobody | None |

All four configuration tests passed.

Runtime enforcement requires separate validation.

[Permission tests](tests/test_mcp_permissions.py)

[Permission evidence](evidence/16-mcp-permissions.txt)


### Build Context Protection — A02

Five configuration regression tests passed.

Verified configuration:

- Environment file exclusion rules.
- Environment configuration variants.
- Nested environment file exclusions.
- Git metadata exclusion.
- MCP default exclusion policy.

These tests validate declared build rules.
Runtime secret management, effective image contents
and TLS enforcement require separate validation.

[Test source](tests/test_build_protection.py)

[Combined test results](evidence/18-build-protection.txt)


### Input Validation — A03

Component: FastAPI manager support agent.
Endpoint: POST /agent/query
Source: services/agent/routes.py

Implemented controls:

- Minimum question length of one character.
- Maximum question length of 2000 characters.
- Rejection of whitespace-only questions.
- Mandatory question field.
- Boundary value validation.

Six additional regression tests passed.

These controls validate request structure and length.
Prompt injection protection requires separate evidence.

[Test source](tests/test_agent_validation.py)

[Combined results](evidence/20-agent-validation-retry.txt)


### Dependency Management — A06 and A08

The dependency inventory includes:

- Python backend dependencies.
- AI and MCP dependencies.
- Customer website dependencies.
- Backoffice dependencies.

Verified controls:

- Python lockfile consistency.
- Website dependency declaration consistency.
- Backoffice dependency declaration consistency.
- Dependency inventory generation.

Known vulnerability status, artifact provenance,
build integrity and RAG document integrity require
additional verification.

[Dependency inventory](evidence/21-dependency-inventory.txt)

[Consistency results](evidence/22-dependency-consistency.txt)


### A09 — Security Logging and Monitoring

Source: services/agent/tracing.py

Five automated regression tests verified:

- Execution identifiers.
- Execution timestamps.
- Execution duration.
- Persistent JSON trace records.
- Exception type and failure status recording.

The tests use synthetic data and mocked agent
execution to validate the actual tracing component.

Privacy review:

New JSON traces exclude conversation content.
Historical records and retention policies require
additional review.

Centralized monitoring and security alerting
have not been independently verified.

[Test source](tests/test_agent_logging.py)

[Execution evidence](evidence/23-agent-logging.txt)

## 8. Limitations

This assessment was performed in an isolated
development environment.

Production SSH access, persistent firewall enforcement,
IPv6 controls and production network exposure have
not been independently verified.

## 9. Interim Assessment Status

Additional evidence and technical review are required
before final security approval.

## 10. References

- https://owasp.org/Top10/2021/
- https://owasp.org/www-project-top-ten/

## 11. Security remediation summary

- SEC-001: MCP non-root execution verified.
- SEC-002: Redis network isolation verified in Docker.
- SEC-003: Agent trace privacy verified with synthetic data.

## 12. Evidence and reproducibility

- [Evidence index](EVIDENCE-INDEX.md)
- [Hardening report](hardening/container-hardening.md)
- [Regression tests](evidence/26-privacy-regression.txt)
- [Dependency inventory](evidence/21-dependency-inventory.txt)
- [Dependency consistency](evidence/22-dependency-consistency.txt)

Dedicated OWASP regression suite: 32 passed.

Full OWASP assessment remains in progress.

## 13. Risk assessment and remediation register

### Assessment criteria

Risk prioritization considers potential impact,
exposure, existing controls and available evidence.

Ratings are preliminary and limited to the
observed development environment.

| ID | Finding | Preliminary severity | Status |
|---|---|---|---|
| SEC-001 | MCP privileged execution | Medium | Remediated in Docker |
| SEC-002 | Redis host port mapping | Low | Remediated in laboratory |
| SEC-003 | Conversation content in JSON traces | Medium | Remediated for new traces |

### SEC-001 — Risk justification

Unnecessary privileged execution increases the
potential impact of application incidents.
The container now runs with UID 10001.

### SEC-002 — Risk justification

The original mapping was restricted to localhost.
External exposure was not demonstrated.
Removing the mapping reduces unnecessary access.

### SEC-003 — Risk justification

Conversation persistence may retain personal
information beyond operational requirements.
New JSON traces use an operational metadata
allowlist. Historical retention remains pending.

### Residual risk

- Production deployment verification.
- Persistent host firewall enforcement.
- Historical log retention and protection.
- Complete authorization and dependency review.
- Human approval workflow verification.

### Critical findings

The current evidence does not establish two
critical vulnerabilities. Final severity requires
contextual assessment and technical review.

## 14. Cross-Component Integration Tracking

The following components have been developed
in separate feature branches and are awaiting review.

| Component | Pull Request | Relevant OWASP categories |
|---|---|---|
| Agent Memory | [PR #18](https://github.com/Itzidon/ai-engineering-company-project-monorepo/pull/18) | A01, A04, A09 |
| Agent Guardrails | [PR #19](https://github.com/Itzidon/ai-engineering-company-project-monorepo/pull/19) | A01, A03, A04 |
| RFP Intake | [PR #20](https://github.com/Itzidon/ai-engineering-company-project-monorepo/pull/20) | A03, A04 |
| RFP Response Generation | [PR #21](https://github.com/Itzidon/ai-engineering-company-project-monorepo/pull/21) | A04, A08 |
| RFP Human Approval | [PR #22](https://github.com/Itzidon/ai-engineering-company-project-monorepo/pull/22) | A01, A04 |
| SSE Notifications | [PR #23](https://github.com/Itzidon/ai-engineering-company-project-monorepo/pull/23) | A01, A05, A07 |
| WebSocket Chat | [PR #24](https://github.com/Itzidon/ai-engineering-company-project-monorepo/pull/24) | A01, A03, A07 |

### Integration considerations

These pull requests are referenced for traceability.
Their security controls require separate verification
before being included in the final integrated assessment.

### Post-integration validation plan

- Repeat automated regression tests.
- Verify authorization boundaries.
- Confirm human approval workflows.
- Validate real-time communication controls.
- Review agent memory and privacy controls.
- Update the security assessment matrix.

[Integration evidence](evidence/27-integration-status.txt)

## 15. Frontend Regression Testing

Component: Brasaland Backoffice
Framework: Jest

| Metric | Result |
|---|---|
| Test suites | 4 passed |
| Tests | 75 passed |
| Failures | 0 |

The existing frontend regression suite completed
successfully in the development environment.

These functional tests complement the security
assessment. Specific OWASP controls require
independent verification.

[Frontend test evidence](evidence/28-frontend-tests.txt)

### Consolidated test results

| Test suite | Passed |
|---|---:|
| Security and configuration regression tests | 32 |
| Backoffice functional tests | 75 |
| Total across separate executions | 107 |

## 16. Backend Security and Regression Testing

Framework: Pytest
Environment: GitHub Codespaces

### Results

- Passed: 174
- Failed: 0
- Warnings: 1
- Execution time: 87.16 seconds

### A01 - Access Control

Source: services/api/tests/test_auth.py
Test: test_permissions

Verified rejection of unauthorized user operations
with HTTP 403 responses.

### A07 - Authentication

Source: services/api/tests/test_auth.py
Test: test_invalid_and_expired_tokens

Verified authentication rejection for missing,
invalid and expired credentials.

### A03 - Input Validation

Source: services/api/tests/test_incidents.py
Test: test_request_validation_error_does_not_echo_sensitive_input

Verified HTTP 422 responses and exclusion of
sensitive input from validation error responses.

### Business Rule Validation

Source: services/api/tests/test_suppliers.py
Test: test_create_duplicate_name_conflict

Verified HTTP 409 for duplicate supplier names
without exposing the supplier name in the response.

[Backend regression evidence](evidence/29-backend-regression.txt)

### Consolidated results

| Suite | Passed |
|---|---:|
| Security regression | 32 |
| Frontend Jest | 75 |
| Backend Pytest | 174 |
| Total across separate executions | 281 |

Functional regression results provide supporting
evidence for the specific controls described above.
They do not establish complete OWASP compliance.

## 17. Frontend Security Control Evidence

### A07 - Session management

Source: uis/backoffice/tests/suppliers-api.test.ts

Existing tests cover expired session cleanup
and redirection behavior.

### A09 - Error handling

Sources:
- uis/backoffice/tests/suppliers-api.test.ts
- uis/backoffice/tests/incidents-api.test.ts

Existing tests cover network and server errors
without exposing internal error details.

Centralized monitoring remains unverified.

### Additional input and response controls

- Incident query filter encoding.
- Malformed JSON handling.
- Safe handling of empty responses.

These controls do not establish complete
output encoding or injection protection.

[Frontend execution evidence](evidence/28-frontend-tests.txt)


## 18. Human Approval Validation — A04

The RFP approval workflow was tested independently
using the source snapshot from PR #22.

- Commit: c94b363ec4c44269822b7340b5ef2979f2a6656a
- Test file: tests/pipelines/test_rfp_approval.py
- Execution mode: rules
- PostgreSQL integration disabled
- Tests passed: 6
- Failures: 0
- Warnings: 1

The tests provide evidence for the RFP approval workflow.
Other high-impact actions and post-integration validation
remain pending.

No feature branches were merged during this validation.

[Human approval evidence](evidence/30-human-approval.txt)

### Recorded test results

| Scope | Passed |
|---|---:|
| OWASP regression | 32 |
| Frontend | 75 |
| Backend | 174 |
| Separate RFP approval snapshot | 6 |

The 281 regression tests and 6 independent approval
tests were executed separately.


## 19. Agent Guardrails Validation — A03

The existing agent guardrails regression suite was
executed independently using the source snapshot
from PR #19.

- Commit: 491894ae721aa2c94458dbc5789605d971e6cfdc
- Test file: tests/agent/test_guardrails.py
- Tests passed: 46
- Failures: 0
- Warnings: 1

### Scope and limitations

The results provide regression evidence for the
agent guardrails implemented in the tested snapshot.

Integrated runtime validation remains pending.
These results do not establish complete protection
against prompt injection.

No feature branches were merged during testing.

[Agent guardrails evidence](evidence/31-agent-guardrails.txt)


## 20. Guardrails Access Control — A01

Endpoint: GET /agent/guardrails/summary

Source: tests/agent/test_guardrails.py
Test: test_api_and_summary
Reference: PR #19

| User | Expected HTTP status | Result |
|---|---:|---|
| Unauthenticated | 401 | Passed |
| Manager | 403 | Passed |
| Administrator | 200 | Passed |

The automated test validates role-based access
using FastAPI TestClient and mocked user storage.

This test is included in the 46 guardrails tests
previously recorded and is not counted twice.

Production authorization and integrated deployment
validation remain pending.

[Access control evidence](evidence/31-agent-guardrails.txt)


## 21. Agent Security Monitoring — A09

Source: tests/agent/test_guardrails.py
Test: test_observability
Reference: PR #19

### Verified controls

- Security failure classification.
- Content failure classification.
- Structural failure classification.
- Positive event counters.
- Guardrail log marker generation.

The automated test validates event classification
and logging using mocked agent execution.

### Limitations

Centralized monitoring, alert delivery, backend
security event coverage and production log retention
require separate validation.

This test is included in the existing 46 guardrails
tests and is not counted twice.

[Monitoring evidence](evidence/31-agent-guardrails.txt)


## 22. Backend Security Controls

### A01 - Broken Access Control

- Restricted user management operations.
- HTTP 403 responses for unauthorized roles.
- Source: services/api/tests/test_auth.py (93-97).

### A07 - Authentication Failures

- Invalid and expired token rejection.
- Unknown users and incorrect passwords rejected.
- Inactive account rejection.
- Source: services/api/tests/test_auth.py (113-131, 206).

### A09 - Security Logging

- Internal error details excluded from captured logs.
- Traceback exclusion verified.
- Password recovery delivery failures logged.
- Sources: services/api/tests/test_incidents.py (154-155)
  and services/api/tests/test_auth.py (158).

### Results

- Passed: 103
- Failed: 0
- Warnings: 1

Targeted regression results are excluded from
cumulative totals to prevent double counting.

Centralized monitoring and production log
retention require separate validation.

[Backend security evidence](evidence/32-backend-security-controls.txt)


## 23. Frontend Access Controls — A01 / A07

Source: uis/backoffice/tests/suppliers-api.test.ts
Reference lines: 110-133

### Verified frontend behavior

| Control | Result |
|---|---|
| JWT authorization header | Passed |
| Expired session handling | Passed |
| Token removal before redirect | Passed |
| HTTP 401 login redirect | Passed |
| HTTP 403 safe error handling | Passed |
| HTTP 500 safe error handling | Passed |

### Results

- Test suites passed: 1
- Tests passed: 22
- Failures: 0

These tests use mocked API responses.

Server-side role enforcement and integrated
authorization require separate validation.

Results are excluded from cumulative totals
to prevent double counting.

[Frontend access evidence](evidence/33-frontend-access-controls.txt)


## 24. RAG Document Integrity — A08

### Source document verification

| Document | Git consistency |
|---|---|
| Loyalty program | Passed |
| Waste protocol | Passed |
| Menu and allergens | Passed |
| Supplier ordering | Passed |

All four source documents were checked for:

- File availability.
- Non-empty content.
- UTF-8 encoding.
- SHA-256 digest recording.
- Byte-level consistency with the recorded Git commit.

### RAG regression testing

Five automated tests passed covering retrieval,
empty results, answer generation, missing context
and rejection of invented numerical information.

These regression tests are excluded from cumulative
totals to avoid double counting.

### Limitations

Source authenticity, production vector database
integrity and automated ingestion-time integrity
enforcement require separate validation.

[RAG regression evidence](evidence/34-rag-validation.txt)

[Document integrity evidence](evidence/35-rag-document-integrity.txt)


## 25. Frontend Deployment Configuration — A05

The effective Docker Compose configuration was
validated using docker compose config.

| Interface | Port | Host binding | Result |
|---|---|---|---|
| Website | 3000 | 127.0.0.1 | Passed |
| Backoffice | 3001 | 127.0.0.1 | Passed |

Both frontend services are configured with
loopback-only host port bindings.

### Limitations

This validation covers local Docker Compose
configuration only.

Production exposure, forwarded port visibility,
HTTPS termination and reverse proxy configuration
require separate validation.

[Deployment evidence](evidence/36-frontend-deployment.txt)


## 26. Business Approval Controls — A04

Source: tests/pipelines/test_rfp_approval.py
Reference: PR #22, lines 124-164.

### Verified workflow behavior

- CEO rejection returns the proposal to waiting status.
- Business conflicts prevent normal approval progression.
- Revision limits are enforced.
- Approval state remains isolated between proposals.

### Scope limitations

These tests validate workflow business rules.

Authenticated actor permissions, frontend confirmation,
other high-impact operations and integrated deployment
require separate validation.

Previously recorded tests are not counted again.

[Approval evidence](evidence/30-human-approval.txt)


### Frontend confirmation review

A targeted source review identified seven matches
related to password confirmation fields.

Reviewed components:

- uis/backoffice/app/account/change-password/page.tsx
- uis/backoffice/app/reset-password/page.tsx

These matches concern password input confirmation.

Explicit confirmation of sensitive business actions
remains unverified.

Further validation should cover supplier status
changes, commercial approvals and other high-impact
operations in the integrated application.

Status: Pending validation.


## 27. External Tool Routing

Source: tests/pipelines/test_external_tools_evals.py

### Verified behavior

- Incident query routing.
- Inventory query routing.
- Knowledge retrieval routing.
- Combined query routing.
- Mocked MCP timeout fallback.

### Results

- Passed: 5
- Deselected: 6
- Failures: 0

These tests provide functional routing evidence.

### A10 limitations

Outbound destination restrictions, server-side
request policies and external destination validation
remain pending.

These results are excluded from cumulative totals
to prevent double counting.

[Tool routing evidence](evidence/37-tool-routing.txt)

## 28. Brasaland-specific audit coverage

The audit scope follows the official Brasaland briefing.

| Component | Assessment status | Remaining verification |
|---|---|---|
| Manager Support Agent | Partially assessed | Integrated authorization |
| Training RAG Assistant | Document integrity tested | Integrated content protection |
| MCP Incident Manager | Permission tests available | Runtime authorization |
| MCP Inventory | Read-only controls reviewed | Integrated enforcement |
| SSE Dashboard | Separate PR #23 | Integrated channel security |
| WebSocket Chat | Separate PR #24 | Integrated session security |
| Supplier management | Regression tests available | Transaction authorization |
| Supplier order pipeline | Documentation reviewed | Implementation and approval controls |
| POS integration | Implementation not established by current evidence | Payment credential protection |
| Brasa Points | Knowledge documents verified | Customer transaction authorization |
| Customer frontend | Partial assessment | HTTPS and output encoding |

### Assessment limitations

The presence of business documentation does not
demonstrate operational integration or security enforcement.

Components maintained in separate pull requests require
additional verification after approved integration.

Unverified components remain open assessment items.
They are not classified as secure or automatically
excluded from the audit.

### Official business context

[Brasaland security briefing](https://github.com/4GeeksAcademy/ai-engineering-syllabus/blob/main/content/contexts/cybersecurity-analysis/brasaland-BRIEFING.md)

## 29. Final Backend Regression and Coverage Validation

### Execution environment

- Platform: GitHub Codespaces.
- Framework: Pytest.
- Coverage threshold: 70%.
- Test scope: services/api/tests/.

### Latest verified results

| Metric | Result |
|---|---:|
| Backend tests passed | 203 |
| Failed tests | 0 |
| Warnings | 1 |
| Required coverage | 70% |
| Achieved coverage | 91.36% |
| Execution time | 87.57 seconds |

The backend regression suite exceeded the configured
coverage threshold by 21.36 percentage points.

The previous execution of 174 passing backend tests
is retained as historical evidence.

Both executions are reported separately to prevent
double counting.

### Latest regression summary

| Test suite | Passed |
|---|---:|
| OWASP security regression | 32 |
| Frontend regression | 75 |
| Backend regression | 203 |
| Total across separate suites | 310 |

### Reproducibility

Run from the repository root:

    .venv/bin/python -m pytest services/api/tests/ -q --tb=short

### Evidence

[Backend coverage and regression results](evidence/38-backend-coverage.txt)

Coverage measures exercised code within the configured
scope. It does not establish complete security compliance.

## 30. Additional Agent Security Validation

Eight additional regression tests were implemented.

### Agent request validation

- Missing ticket identifiers.
- Invalid ticket identifiers.
- Empty requests.
- Prevention of unnecessary MCP invocations.

### MCP client configuration

- Missing authentication token rejection.
- Empty authentication token rejection.
- Default destination verification.
- Configured destination verification.

### Updated regression results

| Test suite | Passed |
|---|---:|
| Backend regression | 203 |
| Frontend regression | 75 |
| OWASP security regression | 40 |
| Total across separate suites | 318 |

Backend coverage: 91.36%.

### A10 assessment limitations

The tests verify request validation and MCP client
configuration using mocked dependencies.

They do not establish comprehensive outbound
destination restrictions or complete SSRF protection.

Additional integration validation remains required.

[Security regression evidence](evidence/39-security-regression.txt)

## 31. Agent Tool Contract Validation

Three automated tests validate the expected
incident lookup workflow.

Verified behavior:

- Expected MCP tool selection.
- Structured ticket identifier arguments.
- Single tool invocation per request.
- Successful processing of simulated responses.

Results: 3 passed.

The tests use synthetic credentials and mocked
dependencies without external network access.

These tests verify functional tool selection.
Outbound destination enforcement remains pending.

[Agent tool contract evidence](evidence/40-agent-tool-contract.txt)

## 32. Continuous Server Hardening

Security maintenance should continue throughout
the application lifecycle.

Recommended operational procedures:

- Review authentication logs regularly.
- Verify SSH key-based authentication.
- Restrict administrative privileges.
- Review file ownership and directory permissions.
- Validate firewall policies after deployments.
- Review exposed services and network bindings.
- Maintain dependency updates.
- Schedule recurring security assessments.

These procedures constitute a maintenance plan.
Continuous production enforcement remains unverified.

## 33. OWASP 2021 and 2025 Alignment

The original assessment retains the OWASP 2021
classification consistent with the Brasaland briefing.

The following mapping incorporates the 2025 edition
covered in the training materials.

| OWASP 2025 | Risk | Related 2021 category |
|---|---|---|
| A01 | Broken Access Control | A01 and A10 |
| A02 | Security Misconfiguration | A05 |
| A03 | Software Supply Chain Failures | A06 expanded |
| A04 | Cryptographic Failures | A02 |
| A05 | Injection | A03 |
| A06 | Insecure Design | A04 |
| A07 | Authentication Failures | A07 |
| A08 | Software or Data Integrity Failures | A08 |
| A09 | Security Logging and Alerting Failures | A09 |
| A10 | Mishandling of Exceptional Conditions | New category |

The mapping preserves historical findings and
does not change their assessed severity.

[OWASP Top 10:2025](https://top10.owasp.org/2025/)

## 34. OWASP 2025 Evidence Mapping

| Category | Available evidence | Remaining work |
|---|---|---|
| A01 | [MCP permissions](evidence/16-mcp-permissions.txt) | Authorization and destination enforcement |
| A02 | [Redis isolation](evidence/11-redis-after.txt) | Production configuration |
| A03 | [Dependency inventory](evidence/21-dependency-inventory.txt) | Supply chain review |
| A04 | [Build protection](evidence/18-build-protection.txt) | TLS and secret lifecycle |
| A05 | [Input validation](evidence/20-agent-validation-retry.txt) | Integrated injection protection |
| A06 | [Human approval](evidence/30-human-approval.txt) | Business authorization enforcement |
| A07 | [Backend security](evidence/32-backend-security-controls.txt) | Complete session lifecycle |
| A08 | [RAG document integrity](evidence/35-rag-document-integrity.txt) | Artifact provenance |
| A09 | [Agent logging](evidence/23-agent-logging.txt) | Centralized alerting |
| A10 | [Timeout handling](evidence/37-tool-routing.txt) | Exception handling across components |

Evidence links identify assessed controls.
They do not establish complete category coverage.

## 35. Exceptional Conditions and Safe Failure

The application should handle unexpected failures
without granting additional privileges or exposing
sensitive information.

Existing evidence includes:

- Simulated MCP timeout fallback.
- Invalid ticket request rejection.
- Missing MCP credential rejection.
- Structured incident lookup arguments.
- Sensitive trace content minimization.

Supporting evidence:

- [External tool routing](evidence/37-tool-routing.txt)
- [Security regression](evidence/39-security-regression.txt)
- [Agent tool contract](evidence/40-agent-tool-contract.txt)

Remaining validation:

- Consistent error handling across services.
- Safe failure of sensitive transactions.
- Resource exhaustion controls.
- Transaction consistency and recovery.
- Production error monitoring.

## 36. OWASP LLM Application Security 2026

### Assessment approach

The assessment considers untrusted inputs, access
to sensitive information, external communication
and irreversible business operations.

Authorization and approval decisions should be
enforced by deterministic application controls.

### LLM Risk Register

| ID | Risk | Current assessment |
|---|---|---|
| LLM01 | Prompt Injection | Direct and indirect injection tests on NIST branch |
| LLM02 | Sensitive Information Disclosure | JSON trace minimization tested |
| LLM03 | Excessive Agency | MCP permissions partially verified |
| LLM04 | Supply Chain | Dependency inventory available |
| LLM05 | Data and Model Poisoning | RAG document consistency verified |
| LLM06 | Unbounded Consumption | Timeout tests and separate rate limiting implementation |
| LLM07 | Misinformation | RAG retrieval available, factual accuracy requires evaluation |
| LLM08 | Hidden Context Exposure | Credential and prompt isolation require verification |
| LLM09 | Vector and Embedding Weaknesses | Vector isolation requires verification |
| LLM10 | Improper Output Handling | Structured tool arguments tested, downstream validation pending |

### Containment principles

- Treat external content as untrusted.
- Minimize sensitive information supplied to models.
- Keep credentials outside model prompts.
- Restrict tools to necessary capabilities.
- Enforce authorization outside the language model.
- Require explicit approval for high-impact actions.
- Validate model outputs before downstream use.
- Establish resource limits and monitoring.
- Verify important claims against authoritative sources.

### Cross-branch evidence

- [Direct prompt injection tests](https://github.com/Itzidon/ai-engineering-company-project-monorepo/blob/feature/nist-security-practices/docs/nist/tests/test_prompt_injection.py)
- [Indirect prompt injection tests](https://github.com/Itzidon/ai-engineering-company-project-monorepo/blob/feature/nist-security-practices/docs/nist/tests/test_indirect_injection.py)
- [Human confirmation evidence](https://github.com/Itzidon/ai-engineering-company-project-monorepo/blob/feature/nist-security-practices/docs/nist/evidence/11-browser-confirmation.txt)

These separate controls require integration review.
Browser confirmation tests use simulated services.

### Assessment limitations

The risk register documents available evidence
and outstanding validation requirements.

It does not constitute certification or complete
protection against LLM security risks.

[OWASP Top 10 for LLM Applications 2026](https://genai.owasp.org/top-10-for-llm-applications-2026/)

## 37. Consolidated Security Remediation Evidence

### 37.1 Remediation overview

| Finding | Before | After | Severity |
|---|---|---|---|
| SEC-001 | MCP UID 0 | UID 10001 | Medium |
| SEC-002 | Redis host port mapping | No published ports | Low |
| SEC-003 | Conversation content persisted | Operational metadata only | Medium |

### 37.2 MCP least privilege

The MCP service previously executed with unnecessary
root privileges inside its container.

The remediation introduces a dedicated non-root
execution identity while preserving application startup.

- [Before](evidence/04-mcp-before.txt)
- [After](evidence/05-mcp-after.txt)
- [Runtime validation](evidence/07-mcp-runtime-validation.txt)

### 37.3 Redis network isolation

The original Redis configuration published its port
on the host loopback interface.

The updated configuration removes host port publication
while preserving internal connectivity.

- [Before](evidence/10-redis-before.txt)
- [After](evidence/11-redis-after.txt)

### 37.4 AI conversation privacy

Synthetic execution traces were evaluated before
and after implementing data minimization.

| Data field | Before | After |
|---|---|---|
| Customer question | Stored | Excluded |
| Generated answer | Stored | Excluded |
| Execution ID | Stored | Preserved |
| Timestamp | Stored | Preserved |
| Execution status | Stored | Preserved |

The remediation reduces unnecessary retention of
conversation content while preserving operational
metadata for troubleshooting.

- [Before](evidence/24-privacy-before.txt)
- [After](evidence/25-privacy-after.txt)
- [Regression results](evidence/26-privacy-regression.txt)
- [Privacy tests](tests/test_trace_privacy.py)

### 37.5 Server hardening verification

| Control | Observed result |
|---|---|
| SSH root login configuration | Disabled |
| Dedicated operational user | brasaland |
| Application directory | 750 |
| Log directory | 750 |
| Configuration directory | 700 |
| IPv4 INPUT policy | DROP |
| IPv4 FORWARD policy | DROP |
| SSH firewall access | Restricted source range |
| HTTPS firewall rule | TCP 443 allowed |

- [Server hardening evidence](evidence/13-server-hardening.txt)
- [Firewall simulation](evidence/14-firewall-dry-run.txt)
- [Firewall runtime evidence](evidence/15-firewall-runtime.txt)

### 37.6 Scope and acceptance limitations

The three remediations have documented before-and-after
evidence within the assessed development environment.

Severity ratings reflect the available evidence and
observed exposure.

The assessment does not establish two critical-severity
findings or production-wide security assurance.

Final acceptance remains subject to technical review.
