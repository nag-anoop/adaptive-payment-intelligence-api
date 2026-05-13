# Adaptive Payment Intelligence API

Adaptive Payment Intelligence API is a bank-first, multi-tenant, recommendation-only decisioning platform for recurring payments and due-payment workflows. It accepts bank-owned or explicitly consented payment context, calculates deterministic risk, returns safe recommendations, records audit evidence, and exposes operational analytics without executing payments.

The project is built for engineers who want to understand, run, test, extend, and operate an enterprise-style FastAPI service with Postgres, Redis, Alembic, Docker Compose, Prometheus, Grafana, CI checks, and contributor-focused documentation.

## What This Project Does

- Scores recurring mandate and due-payment risk before payment attempts.
- Ingests sanitized balance snapshots supplied by banks or consent-backed flows.
- Generates recommendation-only actions such as nudges, retry guidance, explanations, and handoff records.
- Persists risk decisions, audit timelines, idempotency records, payment attempts, nudges, and analytics inputs.
- Enforces tenant scoping with partner ID and API-key authentication.
- Protects mutation retries with idempotency keys.
- Provides OpenAPI docs, a static developer docs site, and a Streamlit demo frontend.
- Ships a local observability stack with Prometheus, Grafana, cAdvisor, dashboards, and alert rules.

## Non-Execution Boundary

APIX is not a payment processor. It must never:

- execute payments
- initiate debits
- register, pause, cancel, or modify mandates directly
- collect UPI PINs or equivalent payment secrets
- store raw payment credentials
- pool, hold, settle, or move funds
- scrape customer bank accounts

The API returns risk scores, reason codes, recommendations, explanations, audit evidence, analytics, and handoff records for bank-controlled journeys.

## Core Capabilities

| Capability | Description |
| --- | --- |
| Tenant management | Register and retrieve bank tenant configuration. |
| API-key auth | Authenticate protected routes using `X-Partner-Id` and `X-API-Key`. |
| Idempotency | Make mutating requests retry-safe with `X-Idempotency-Key`. |
| Balance snapshots | Store sanitized, tenant-scoped balance context supplied by bank systems. |
| Mandate risk | Score recurring mandate risk with deterministic reason codes. |
| Obligation risk | Score broader due-payment types such as EMI, invoice, utility, rent, premium, and education fees. |
| Recommendations | Return safe customer or operations recommendations inside the non-execution boundary. |
| Nudges and explanations | Generate safe message templates and audience-specific decision explanations. |
| Handoffs | Record non-execution handoffs into bank-owned authorization or servicing flows. |
| Audit | Reconstruct decision timelines by tenant and decision ID. |
| Analytics | Track recovery uplift, reason-code performance, attempts, nudges, and portfolio risk signals. |
| Docs chat | Query bundled docs through local retrieval or optional server-side LLM providers. |
| Observability | Monitor latency, throughput, errors, auth failures, rate limits, idempotency conflicts, and risk outcomes. |

## Architecture At A Glance

```mermaid
flowchart TB
    Bank["Bank backend / app"] --> API["FastAPI API"]
    Demo["Streamlit demo"] --> API
    Docs["Static docs site"] --> API

    subgraph API["FastAPI service"]
        Middleware["Trace IDs, CORS, body limits, security headers"]
        Auth["Partner auth + scopes"]
        Routers["API routers"]
        Services["Domain services"]
        Repos["Tenant-scoped repositories"]
    end

    API --> Postgres[(PostgreSQL + pgvector image)]
    API --> Redis[(Redis)]
    Prometheus["Prometheus"] --> Metrics["/internal/metrics"]
    Metrics --> API
    Grafana["Grafana dashboard"] --> Prometheus
    cAdvisor["cAdvisor"] --> Prometheus
```

Primary request lifecycle:

1. Middleware assigns or propagates `X-Trace-Id`.
2. Protected routes authenticate `X-Partner-Id` and `X-API-Key`.
3. Mutating routes validate `X-Idempotency-Key`.
4. Pydantic schemas validate request bodies.
5. Domain services run consent checks, risk scoring, recommendation guardrails, persistence, audit, and metrics.
6. Repositories enforce tenant-scoped database access.
7. Responses include structured payloads and `X-Trace-Id`.

See [docs/architecture.md](docs/architecture.md) for the full component model, data model, and extension guidance.

## Technology Stack

- Python, FastAPI, Starlette
- Pydantic v2 and pydantic-settings
- SQLAlchemy 2
- Alembic migrations
- PostgreSQL using the `pgvector/pgvector:pg16` image
- Redis
- Streamlit demo frontend
- Prometheus, Grafana Enterprise, cAdvisor
- Pytest, pytest-bdd, pytest-cov
- Docker and Docker Compose
- GitHub Actions for quality and OpenAPI drift checks

## Repository Layout

```text
.
├── app/
│   ├── api/                 # FastAPI route handlers and dependencies
│   ├── core/                # errors, enums, guardrails, logging, security
│   ├── db/                  # database engine/session and migration helpers
│   ├── models/              # SQLAlchemy models
│   ├── repositories/        # tenant-scoped persistence access
│   ├── schemas/             # Pydantic contracts
│   └── services/            # domain logic and orchestration
├── alembic/                 # database migrations
├── docs/                    # maintained engineering docs
├── docs_site/               # static developer documentation site
├── frontend/                # Streamlit demo UI
├── observability/           # Prometheus, Grafana, dashboards, alerts
├── scripts/                 # validation, migration, seed, startup helpers
├── tests/                   # unit, API, guardrail, and integration-control tests
├── .github/workflows/       # CI and OpenAPI drift workflows
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Quick Start

### Prerequisites

- Git
- Docker Desktop or Docker Engine with Docker Compose
- Python 3.11+ if running tests outside Docker

### Run The Full Local Stack

```bash
git clone <repo-url>
cd "Adaptive Payment Intelligence API"
cp .env.example .env

docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api python scripts/seed_demo_data.py
```

Local URLs:

| Service | URL |
| --- | --- |
| API base | `http://localhost:8000/api/v1` |
| OpenAPI Swagger UI | `http://localhost:8000/api/v1/docs` |
| ReDoc | `http://localhost:8000/api/v1/redoc` |
| Streamlit demo | `http://localhost:8501` |
| Prometheus | `http://localhost:9090` |
| Grafana | `http://localhost:3001` |
| cAdvisor | `http://localhost:8082` |
| Static docs site | `docs_site/index.html` |

Demo API credentials:

```http
X-Partner-Id: BANK_001
X-API-Key: demo-api-key-1234
```

Grafana local login:

```text
admin / apix-admin
```

Change demo credentials before using any shared or externally reachable environment.

## Run Tests Locally

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
pytest
```

Run the full quality gate:

```bash
python -m compileall app alembic scripts
python scripts/check_docs_site.py
python scripts/check_openapi.py
pytest --cov=app --cov-report=term-missing --cov-fail-under=85
```

## API Usage

Base URL:

```text
http://localhost:8000/api/v1
```

Protected endpoints require:

```http
X-Partner-Id: BANK_001
X-API-Key: demo-api-key-1234
```

Mutating endpoints require:

```http
X-Idempotency-Key: <unique operation key>
```

Optional request correlation:

```http
X-Trace-Id: <client trace id>
```

### Example Risk Request

```bash
curl -sS -X POST "http://localhost:8000/api/v1/mandates/risk" \
  -H "Content-Type: application/json" \
  -H "X-Partner-Id: BANK_001" \
  -H "X-API-Key: demo-api-key-1234" \
  -H "X-Idempotency-Key: risk-demo-001" \
  -d '{
    "decision_id": "DECISION_123",
    "mandate_ref": "MANDATE_001",
    "user_ref": "USER_001",
    "amount": 2500,
    "currency": "INR",
    "due_date": "2026-05-05",
    "payment_category": "UTILITY",
    "available_balance": 15000,
    "upcoming_outflows": 2000,
    "consent_id": "CONSENT_DEMO_001",
    "consent_status": "ACTIVE"
  }'
```

See [docs/api.md](docs/api.md) and [docs/openapi.json](docs/openapi.json) for endpoint groups and the generated contract.

## Key Endpoint Groups

| Area | Endpoints |
| --- | --- |
| Health | `GET /health` |
| Tenants | `POST /tenants`, `GET /tenants/{partner_id}` |
| Balance context | `POST /balances/snapshots` |
| Mandate decisioning | `POST /mandates/risk`, `POST /mandates/batch-risk` |
| Obligation decisioning | `POST /obligations/risk` |
| Recommendations | `POST /recommendations/payment-action`, `POST /retries/optimize` |
| Nudges and outcomes | `POST /nudges/generate`, `POST /nudges/events`, `POST /outcomes/attempts` |
| Explanations | `POST /explanations` |
| Analytics | `GET /analytics/recovery-uplift`, `GET /analytics/reason-code-performance` |
| Handoffs | `POST /handoffs` |
| Audit | `GET /audit/decisions/{decision_id}` |
| Metrics | `GET /metrics`, `GET /internal/metrics` |
| Docs chat | `POST /docs-chat/query` |
| Optional copilot | `POST /copilot/query` when enabled |

## Configuration

Configuration is loaded from environment variables. Start from `.env.example`.

Important settings:

| Variable | Purpose |
| --- | --- |
| `APP_ENV` | Runtime environment label. |
| `DATABASE_URL` | SQLAlchemy database URL. |
| `REDIS_URL` | Redis URL. |
| `DEFAULT_PARTNER_ID` | Demo tenant ID. |
| `DEFAULT_API_KEY` | Demo API key. |
| `API_KEY_SALT` | HMAC salt for API-key hashing. |
| `METRICS_SCRAPE_TOKEN` | Bearer token for `/internal/metrics`. |
| `CORS_ALLOW_ORIGINS` | Comma-separated CORS allowlist. |
| `MAX_REQUEST_BYTES` | Request body size limit. |
| `DEFAULT_RATE_LIMIT_PER_MINUTE` | Default tenant rate limit. |
| `ALLOW_METADATA_CREATE_ALL` | Local fallback schema creation toggle. |
| `ENABLE_LLM` | Optional LLM feature flag. |
| `ENABLE_VECTOR_SEARCH` | Optional vector-search feature flag. |
| `ENABLE_LANGGRAPH_COPILOT` | Optional copilot route feature flag. |
| `ENABLE_POLICY_RAG` | Optional policy retrieval feature flag. |
| `ENABLE_HISTORICAL_DECISION_SEARCH` | Optional historical search feature flag. |
| `DOCS_CHAT_PROVIDER` | `local`, `openai`, `groq`, `gemini`, or `ollama`. |

Secrets must stay in `.env`, deployment secrets, or a managed vault. Do not commit real API keys.

## Database And Migrations

Alembic is the authoritative schema path.

```bash
docker compose exec api alembic upgrade head
```

Useful commands:

```bash
alembic current
alembic history
alembic revision --autogenerate -m "describe change"
```

Important persistence areas:

- tenants and credentials
- consent context
- balance snapshots
- risk decisions
- obligations
- audit events
- handoffs
- idempotency records
- nudges and payment attempts
- optional knowledge and copilot tables

Repository methods should preserve `partner_id` scoping for tenant-owned data.

## Observability

The local stack includes Prometheus, Grafana Enterprise, and cAdvisor.

Metrics endpoint for Prometheus:

```http
GET /internal/metrics
Authorization: Bearer <METRICS_SCRAPE_TOKEN>
```

Partner-facing metrics endpoint:

```http
GET /api/v1/metrics
X-Partner-Id: BANK_001
X-API-Key: <admin scoped key>
```

The Grafana dashboard tracks:

- API throughput
- p95 latency
- error rate
- scrape health
- errors by endpoint
- risk decisions by risk level
- authentication failures
- rate-limit blocks
- idempotency conflicts
- blocked guardrail actions
- container CPU usage

Prometheus alert rules cover scrape availability, elevated API error rate, authentication failure spikes, and rate-limit spikes. See [docs/observability.md](docs/observability.md).

## Security Model

Implemented controls:

- partner-scoped API-key authentication
- HMAC hashing for stored API-key material
- tenant-scoped repository access
- idempotency conflict detection
- rate-limit controls
- request body size limits
- CORS allowlist
- security response headers
- structured error responses
- internal metrics bearer token
- non-root Docker users

Security contribution rules:

- Do not introduce payment execution paths.
- Do not log secrets, raw API keys, PINs, or payment credentials.
- Keep tenant-owned reads and writes scoped by `partner_id`.
- Add tests for auth failures and tenant mismatch behavior.
- Add idempotency to new mutating routes.

See [docs/security.md](docs/security.md).

## Documentation

Maintained engineering docs:

- [docs/setup.md](docs/setup.md)
- [docs/architecture.md](docs/architecture.md)
- [docs/api.md](docs/api.md)
- [docs/observability.md](docs/observability.md)
- [docs/security.md](docs/security.md)
- [docs/contributing.md](docs/contributing.md)
- [docs/openapi.json](docs/openapi.json)

Static developer docs site:

```bash
python -m http.server 8080 --directory docs_site
```

Then open `http://localhost:8080`.

Docs site pages:

| Page | URL |
| --- | --- |
| Main docs site | `http://localhost:8080/` |
| API specification | `http://localhost:8080/api_reference.html` |
| Security model | `http://localhost:8080/security.html` |
| Regulatory boundaries | `http://localhost:8080/regulatory_boundaries.html` |
| Database design | `http://localhost:8080/database_design.html` |
| ER diagram | `http://localhost:8080/er_diagram.html` |
| Context simulation | `http://localhost:8080/context_flow_simulation.html` |
| Application flow | `http://localhost:8080/application_flow_detailed.html` |
| Workflow animation | `http://localhost:8080/flow.html` |
| OpenAPI JSON | `http://localhost:8080/openapi.json` |

Validate docs site assets:

```bash
python scripts/check_docs_site.py
```

## OpenAPI Contract

Check for drift:

```bash
python scripts/check_openapi.py
```

Regenerate after intentional route or schema changes:

```bash
python scripts/check_openapi.py --write
```

Commit regenerated `docs/openapi.json` and `docs_site/openapi.json` with the code change.

## CI

GitHub Actions workflows:

- `.github/workflows/quality.yml`
- `.github/workflows/openapi-drift.yml`

CI validates:

- dependency installation
- Python module compilation
- static docs site assets
- Alembic migrations against Postgres
- OpenAPI drift
- pytest with coverage threshold

## Contributing

Contributor expectations:

1. Branch from `main`.
2. Keep the change scoped.
3. Add or update tests.
4. Update docs and OpenAPI for contract changes.
5. Run quality gates locally.
6. Open a pull request with a concise summary and test evidence.

Before opening a PR:

```bash
python -m compileall app alembic scripts
python scripts/check_docs_site.py
python scripts/check_openapi.py
pytest --cov=app --cov-report=term-missing --cov-fail-under=85
```

See [docs/contributing.md](docs/contributing.md).

## Common Commands

```bash
# Start services
docker compose up -d --build

# Stop services
docker compose down

# Run migrations
docker compose exec api alembic upgrade head

# Seed demo data
docker compose exec api python scripts/seed_demo_data.py

# API logs
docker compose logs -f api

# Run tests
pytest

# Run coverage gate
pytest --cov=app --cov-report=term-missing --cov-fail-under=85

# Validate OpenAPI drift
python scripts/check_openapi.py

# Validate static docs site
python scripts/check_docs_site.py
```

## Troubleshooting

| Issue | Check |
| --- | --- |
| API auth fails | Confirm seeded demo tenant, `X-Partner-Id`, and `X-API-Key`. |
| Mutating request fails | Include a unique `X-Idempotency-Key`. |
| OpenAPI drift fails | Run `python scripts/check_openapi.py --write` and review the diff. |
| Postgres is unavailable | Run `docker compose ps` and `docker compose logs postgres`. |
| Redis behavior is inconsistent | Confirm `REDIS_URL` and container health. |
| Grafana is empty | Confirm Prometheus targets are healthy at `http://localhost:9090/targets`. |
| Tests import wrong environment | Use a fresh virtualenv and reinstall `requirements.txt`. |

## License

No license file is currently included. Add a `LICENSE` file before distributing or accepting external contributions.
