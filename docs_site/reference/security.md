# Security

The MVP uses API key authentication with `X-Partner-Id` and `X-API-Key`. Credentials carry scopes and a per-minute bank rate limit. Mutating APIs require `X-Idempotency-Key`; replaying the same key with the same request returns the stored response, while changing the body returns `IDEMPOTENCY_CONFLICT`.

Implemented local hardening:

- Bank-scoped authorization for risk, recommendation, handoff, audit, nudge, explanation, admin metrics, and copilot routes.
- Request trace IDs via `X-Trace-Id` or generated UUIDs.
- CORS allowlist from `CORS_ALLOW_ORIGINS`.
- Request body size limit from `MAX_REQUEST_BYTES`.
- Security response headers: `X-Content-Type-Options`, `X-Frame-Options`, and `Referrer-Policy`.
- Structured error responses without stack traces.
- Non-root Docker users for API and frontend images.

Secrets are passed through environment variables and are not baked into Docker images. Demo defaults in compose are for local development only.
