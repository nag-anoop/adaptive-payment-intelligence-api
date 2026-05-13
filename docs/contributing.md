# Contributing

This guide defines the engineering expectations for contributors.

## Workflow

1. Create a branch from `main`.
2. Keep changes scoped to one feature or fix.
3. Add or update tests with behavior changes.
4. Update docs and OpenAPI when contracts change.
5. Run local quality gates.
6. Open a pull request with a concise summary and test evidence.

## Local Quality Gates

```bash
python -m compileall app alembic scripts
python scripts/check_docs_site.py
python scripts/check_openapi.py
pytest --cov=app --cov-report=term-missing --cov-fail-under=85
```

## Coding Standards

- Keep routers thin. Business logic belongs in `app/services/`.
- Keep persistence in `app/repositories/`.
- Use Pydantic schemas for public request and response contracts.
- Preserve tenant scoping in repository methods.
- Prefer deterministic, explainable logic for risk decisions.
- Add Alembic migrations for schema changes.
- Keep comments short and useful.
- Do not add broad abstractions unless they remove real duplication or clarify a stable boundary.

## Testing Expectations

Tests should cover:

- happy path behavior
- validation failures
- authentication failures
- tenant mismatch or authorization failures
- idempotency replay and conflict behavior for mutations
- guardrail blocks for unsafe actions
- OpenAPI drift for schema or route changes

Use focused tests for narrow changes and broader integration tests when changing shared request flow, persistence contracts, or security-sensitive behavior.

## Pull Request Checklist

- [ ] Tests pass locally.
- [ ] Coverage remains at or above the configured threshold.
- [ ] OpenAPI is regenerated for contract changes.
- [ ] Migrations are included for schema changes.
- [ ] Documentation is updated for setup, API, architecture, observability, or security changes.
- [ ] No real secrets or local artifacts are included.
- [ ] Non-execution payment boundary is preserved.

## CI

GitHub Actions run:

- dependency installation
- Python module compilation
- static docs-site validation
- Alembic migration validation on Postgres
- OpenAPI drift check
- pytest with coverage threshold

CI failures should be fixed by correcting the underlying code, contract, migration, or test issue rather than by weakening gates.
