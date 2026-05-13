# Architecture

Adaptive Payment Intelligence API is a multi-tenant FastAPI service for payment decision intelligence. It accepts bank-owned or explicitly consented payment context, calculates deterministic risk, returns safe recommendations, and records audit evidence. It does not execute payment operations.

## Architectural Principles

- Recommendation-only boundary: the API never initiates debits, modifies mandates, collects PINs, stores payment credentials, or moves funds.
- Tenant isolation: every protected request is scoped by `partner_id` and API key credentials.
- Deterministic decisioning: risk scores and reason codes are explainable and versioned.
- Audit-first design: material decisions and handoffs write durable audit records.
- Idempotent mutations: mutating routes require `X-Idempotency-Key` to make retries safe.
- Observable by default: latency, throughput, errors, risk outcomes, auth failures, and guardrail blocks are exported as metrics.

## Runtime Components

```mermaid
flowchart TB
    Bank["Bank backend or app"] --> API["FastAPI service"]
    Demo["Streamlit demo UI"] --> API
    Docs["Static docs site"] --> API

    subgraph API["FastAPI service"]
        Middleware["Middleware: trace IDs, CORS, size limits, security headers"]
        Routers["Routers: health, tenants, balances, mandates, obligations, recommendations, analytics, handoffs, audit, docs chat"]
        Auth["Auth dependency: partner ID + API key + scopes"]
        Services["Domain services: risk, recommendations, consent, idempotency, audit, metrics"]
        Repos["Repositories: tenant-scoped persistence"]
    end

    API --> Postgres[(PostgreSQL)]
    API --> Redis[(Redis)]
    Prom["Prometheus"] --> Metrics["/internal/metrics"]
    Metrics --> API
    Grafana["Grafana dashboards"] --> Prom
```

## Codebase Map

- `app/main.py`: FastAPI app creation, middleware, router registration, startup, and exception handling.
- `app/api/v1/`: HTTP route handlers and request orchestration.
- `app/api/dependencies.py`: authentication, authorization, and partner context dependencies.
- `app/services/`: domain logic, decisioning, guardrails, audit, idempotency, analytics, and docs chat.
- `app/repositories/`: SQLAlchemy data access layer. Repository methods must preserve tenant scoping.
- `app/models/`: SQLAlchemy persistence models.
- `app/schemas/`: Pydantic request and response contracts.
- `app/core/`: shared errors, enums, guardrails, logging, and security helpers.
- `app/db/`: SQLAlchemy engine/session setup and migration utilities.
- `alembic/`: versioned database migrations.
- `frontend/`: Streamlit demo client.
- `observability/`: Prometheus, Grafana, and alerting configuration.
- `tests/`: API, domain, guardrail, and integration-control tests.

## Request Lifecycle

1. Middleware accepts the request, enforces size/security controls, and attaches a trace ID.
2. Protected routes authenticate `X-Partner-Id` and `X-API-Key`.
3. Mutating routes validate `X-Idempotency-Key` and check replay/conflict behavior.
4. Route handlers validate Pydantic schemas and call service-layer orchestration.
5. Services apply consent validation, risk scoring, recommendation guardrails, audit creation, and persistence.
6. Repositories read/write tenant-scoped records in Postgres.
7. Metrics counters/histograms capture request and domain outcomes.
8. Responses return structured payloads and `X-Trace-Id`.

## Primary Domain Flows

### Balance Snapshot

Banks can push sanitized balance context through `/balances/snapshots`. APIX does not fetch balances directly. Later risk requests can reuse the latest fresh tenant-scoped snapshot when explicit balance fields are omitted.

### Mandate Risk

`/mandates/risk` validates consent, computes a deterministic score, maps it to a risk level and reason codes, generates a recommendation, writes a risk decision, and emits an audit event.

### Obligation Risk

`/obligations/risk` generalizes risk scoring for EMI, premium, invoice, utility, rent, education fee, subscription, and other due-payment obligations.

### Recommendations

Recommendations remain advisory. Allowed actions are constrained by guardrails and partner policy. Unsafe or execution-like actions should fail fast.

### Handoffs

`/handoffs` records a non-execution handoff into a bank-controlled flow. The handoff payload is audit evidence, not a payment instruction.

### Analytics

Analytics endpoints summarize recovery uplift, reason-code behavior, attempts, nudges, and portfolio-level risk signals from stored tenant-scoped events.

## Data Model

Important tables:

- `partner_tenants`: tenant profile, type, branding, and policy.
- `api_credentials`: hashed API keys, scopes, status, and rate limits.
- `consent_contexts`: consent ID, status, scope, and evidence.
- `balance_snapshots`: sanitized balance summaries supplied by a bank or consented context.
- `risk_decisions`: primary risk, reason-code, recommendation, policy, and trace record.
- `obligations`: broader due-payment risk entities.
- `audit_events`: immutable timeline of decisions and handoffs.
- `partner_handoffs`: handoff records into partner-owned journeys.
- `idempotency_records`: request hash and stored response for mutation retries.
- `payment_attempts`, `nudges`, `nudge_events`: outcome and engagement measurement.
- `knowledge_documents`, `knowledge_chunks`: local policy/docs retrieval corpus.
- `copilot_conversations`, `copilot_messages`: optional feature-flagged assistant state.

Tenant-scoped business identifiers should use `partner_id` in uniqueness constraints and lookup filters so two partners can use overlapping external IDs safely.

## Extension Guidelines

- Put HTTP concerns in routers and business logic in services.
- Keep repository methods tenant-scoped by default.
- Add or update Pydantic schemas for every public contract change.
- Add Alembic migrations for schema changes.
- Update `docs/openapi.json` for API contract changes.
- Add tests for success, authorization, validation, idempotency, and guardrail failure paths.
- Preserve the non-execution boundary in endpoint names, actions, responses, and docs.
