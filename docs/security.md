# Security

This project handles payment decision context and should be treated as a sensitive financial-services API even in demo form.

## Non-Execution Boundary

The API must never:

- execute payments
- initiate debits
- register, pause, cancel, or modify mandates directly
- collect UPI PINs or equivalent payment secrets
- store raw payment credentials
- pool, hold, settle, or move funds
- scrape customer bank accounts

It may return risk scores, recommendations, explanations, audit evidence, and handoff records for bank-controlled journeys.

## Authentication and Tenant Isolation

Protected routes require:

- `X-Partner-Id`
- `X-API-Key`

API keys are hashed with HMAC SHA-256 using `API_KEY_SALT`. Repository lookups and business identifiers must remain scoped by `partner_id`.

Contributor rule: if a query reads or writes tenant-owned data, `partner_id` should be part of the filter unless there is an explicit platform-admin path.

## Idempotency

Mutating endpoints require `X-Idempotency-Key`. The service stores request hashes and response payloads so retries can safely return the original response. Reusing the same key with a different payload returns an idempotency conflict.

## Secrets

- Real secrets belong in `.env`, deployment secrets, or a managed vault.
- `.env` is ignored by Git.
- `.env.example` may contain placeholder names but no real keys.
- Do not log raw API keys, bearer tokens, customer secrets, or payment credentials.

## Request Hardening

Implemented local controls include:

- CORS allowlist from configuration
- request body size limit
- security response headers
- structured error responses without stack traces
- trace IDs for request correlation
- non-root Docker users for API and frontend images
- bearer-token-protected internal metrics endpoint

## Data Handling

The API should work with sanitized context:

- use customer references rather than raw personal identifiers
- store balance summaries only when bank-owned or explicitly consent-backed
- prefer reason codes and derived signals over raw sensitive inputs
- include consent status and evidence where risk scoring depends on consented context

## Review Checklist

Before merging security-relevant changes, confirm:

- tenant filters cannot be bypassed
- new mutating routes are idempotent
- new recommendations cannot execute payments
- secrets are not committed or logged
- public errors do not expose internals
- migrations do not weaken tenant-scoped uniqueness
- tests cover auth failure and tenant mismatch paths
