# Documentation

This folder is the maintained engineering documentation for Adaptive Payment Intelligence API. It is intended for engineers, reviewers, and contributors who need to run, understand, extend, or operate the project.

## Reading Order

1. [Setup](setup.md) - local prerequisites, Docker startup, migrations, seeding, tests, and troubleshooting.
2. [Architecture](architecture.md) - system purpose, component boundaries, request lifecycle, data model, and extension points.
3. [API](api.md) - authentication, idempotency, endpoint groups, example requests, and OpenAPI generation.
4. [Observability](observability.md) - metrics, dashboards, alerts, logs, traces, and operational signals.
5. [Security](security.md) - non-execution boundary, tenant isolation, auth model, secrets, and hardening notes.
6. [Contributing](contributing.md) - branch workflow, quality gates, coding standards, and review expectations.
7. [OpenAPI JSON](openapi.json) - generated API contract used for drift checks.

## Project Summary

Adaptive Payment Intelligence API is a bank-first, recommendation-only decisioning service for recurring and due-payment workflows. Banks send sanitized payment context and optional balance snapshots. The API returns deterministic risk scores, safe recommendations, audit evidence, analytics, and handoff records without executing payments, collecting PINs, storing payment credentials, or moving funds.

## Maintained Documentation Rules

- Keep setup instructions runnable from a fresh clone.
- Keep architecture docs focused on current code, not future roadmap.
- Keep API details synchronized with `docs/openapi.json`.
- Put long-form generated or marketing content outside `docs/`.
- Update these docs in the same pull request as behavioral changes.
