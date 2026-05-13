# Observability

The project includes a local observability stack suitable for development and non-functional validation. Production deployments should wire the same signal categories into the organization's managed telemetry platform.

## Local Stack

Docker Compose starts:

- Prometheus for metrics collection and local retention.
- Grafana Enterprise for dashboards.
- cAdvisor for container CPU and memory visibility.
- API metrics endpoints from the FastAPI service.

```bash
docker compose up -d --build
```

Local URLs:

- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3001`
- cAdvisor: `http://localhost:8082`

Default local Grafana credentials:

- Username: `admin`
- Password: `apix-admin`

Change these credentials before any shared or externally reachable environment.

## Metrics Endpoints

Internal scrape endpoint:

```http
GET /internal/metrics
Authorization: Bearer <METRICS_SCRAPE_TOKEN>
```

Partner-facing summary endpoint:

```http
GET /api/v1/metrics
X-Partner-Id: BANK_001
X-API-Key: <admin scoped key>
```

## Dashboard Coverage

The provisioned `APIX NFR Overview` dashboard tracks:

- API throughput
- p95 latency
- error rate
- healthy scrape targets
- errors by endpoint
- risk decisions by risk level
- authentication failures
- rate-limit blocks
- idempotency conflicts
- blocked guardrail actions
- container CPU usage

Dashboard source:

```text
observability/grafana/dashboards/apix-overview.json
```

Provisioning source:

```text
observability/grafana/provisioning/
```

## Alerts

Prometheus alert rules are stored in:

```text
observability/prometheus/rules/apix-alerts.yml
```

Current alert categories:

- API metrics scrape unavailable
- Elevated API error rate
- Authentication failure spike
- Rate-limit spike

Production deployments should connect these rules to Alertmanager or the organization's incident-management system.

## Logs and Trace IDs

Every request gets a trace ID from `X-Trace-Id` or a generated UUID. The API echoes it in `X-Trace-Id` response headers. Use this value to correlate:

- client request logs
- API application logs
- audit event rows
- risk decision rows
- error responses

Error handlers normalize domain exceptions into structured responses. Application logs should include enough context to investigate behavior without logging secrets, raw credentials, PINs, or unnecessary customer financial data.

## Enterprise Operating Expectations

For production-grade operation, add:

- managed Postgres backups and restore testing
- Redis persistence or a clear cache-loss recovery policy
- long-term metrics retention through managed Prometheus, Mimir, Thanos, VictoriaMetrics, or equivalent
- SLOs for API availability, p95 latency, and error rate
- alert routing by severity and ownership
- dashboard review as part of release readiness
- centralized logs with trace ID search
- secret rotation runbooks
- migration rollback and forward-fix procedures
