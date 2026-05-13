# Setup

This guide gets a contributor from a fresh clone to a working local stack.

## Prerequisites

- Git
- Docker Desktop or Docker Engine with the Compose plugin
- Python 3.11+ for local validation outside Docker
- Optional: `curl` and `jq` for manual API checks

## Clone and Configure

```bash
git clone <repo-url>
cd "Adaptive Payment Intelligence API"
cp .env.example .env
```

The checked-in `.env.example` contains development-safe placeholders. Real credentials must stay in `.env` or the deployment secret store. `.env` is ignored by Git.

## Start the Full Local Stack

```bash
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api python scripts/seed_demo_data.py
```

Local services:

- API: `http://localhost:8000`
- OpenAPI UI: `http://localhost:8000/api/v1/docs`
- ReDoc: `http://localhost:8000/api/v1/redoc`
- Streamlit demo: `http://localhost:8501`
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3001`
- Static docs site: `docs_site/index.html`

Demo credentials:

- `X-Partner-Id: BANK_001`
- `X-API-Key: demo-api-key-1234`

## Run Without Docker

Use this mode for quick unit-test and route-level work.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
pytest
```

For database-backed API flows, prefer Docker Compose so Postgres and Redis match the expected local topology.

## Database Migrations

Alembic is the authoritative schema path.

```bash
alembic upgrade head
```

The API can create metadata locally as a development fallback, but production and CI should always run migrations explicitly.

Useful commands:

```bash
alembic current
alembic history
alembic revision --autogenerate -m "describe change"
```

## Quality Gates

Run the same checks expected in CI:

```bash
python -m compileall app alembic scripts
python scripts/check_docs_site.py
python scripts/check_openapi.py
pytest --cov=app --cov-report=term-missing --cov-fail-under=85
```

Regenerate OpenAPI after route or schema changes:

```bash
python scripts/check_openapi.py --write
```

## Troubleshooting

- API auth fails: confirm `X-Partner-Id`, `X-API-Key`, and seeded demo data.
- Mutating request fails: include a unique `X-Idempotency-Key`.
- OpenAPI drift fails: run `python scripts/check_openapi.py --write`, review the diff, and commit intentional contract changes.
- Postgres is unavailable: run `docker compose ps` and `docker compose logs postgres`.
- Redis-dependent checks fail: confirm `REDIS_URL` points to the running Redis container.
- Grafana login fails locally: default compose credentials are `admin` / `apix-admin`; change them before shared environments.
