# Brasaland — Container Security Hardening

## 1. MCP Least Privilege

**OWASP:** A05:2021 — Security Misconfiguration

### Initial state
The MCP container was running with UID 0 (root).

### Remediation
Configured USER 10001:10001 in mcps/Dockerfile.

### Verified results
- Runtime UID: 10001.
- Runtime GID: 10001.
- Application initialization: PASS.
- Container running: PASS.
- Unauthenticated HTTP request: 401 Unauthorized.

### Evidence
- [Before](../evidence/04-mcp-before.txt)
- [After](../evidence/05-mcp-after.txt)
- [Application validation](../evidence/07-mcp-runtime-validation.txt)
- [Running service](../evidence/08-mcp-service.txt)
- [Authentication](../evidence/09-mcp-authentication.txt)

## 2. Redis Network Isolation

**OWASP:** A05:2021 — Security Misconfiguration

### Initial state
Redis published port 6379 on the host loopback
interface (127.0.0.1).

Direct internet exposure was not established.

### Remediation
Removed the host port mapping from docker-compose.yml
while preserving internal Docker networking.

### Verified results
- Internal Redis connectivity: PASS.
- Redis PING response: PONG.
- Published host ports: None.
- Docker Compose configuration: Valid.

### Evidence
- [Before](../evidence/10-redis-before.txt)
- [After](../evidence/11-redis-after.txt)

## 3. Validation Scope

Validation performed in GitHub Codespaces using Docker.
Redis was tested in an isolated Compose project.

Host-level SSH, firewall configuration and production
deployment require separate verification.

Final severity classification remains pending.
