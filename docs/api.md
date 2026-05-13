# API

Base URL for local development:

```text
http://localhost:8000/api/v1
```

Generated contract:

- Runtime Swagger UI: `http://localhost:8000/api/v1/docs`
- Runtime ReDoc: `http://localhost:8000/api/v1/redoc`
- Repository contract: [openapi.json](openapi.json)

## Authentication

Protected endpoints require:

```http
X-Partner-Id: BANK_001
X-API-Key: demo-api-key-1234
```

Mutating endpoints also require:

```http
X-Idempotency-Key: <unique operation key>
```

Optional:

```http
X-Trace-Id: <client trace id>
```

The API returns `X-Trace-Id` on responses so callers can correlate application logs, metrics, and audit records.

## Endpoint Groups

### Platform

- `GET /health`
- `GET /metrics`
- `GET /internal/metrics` with bearer scrape token

### Tenant and Authentication

- `POST /tenants`
- `GET /tenants/{partner_id}`

### Balance and Consent Context

- `POST /balances/snapshots`

Banks push sanitized balance summaries. APIX does not scrape accounts or fetch balances directly.

### Decisioning

- `POST /mandates/risk`
- `POST /mandates/batch-risk`
- `POST /obligations/risk`

These endpoints return risk level, score, reason codes, safe recommendations, trace IDs, and audit identifiers.

### Recommendation and Engagement

- `POST /recommendations/payment-action`
- `POST /retries/optimize`
- `POST /nudges/generate`
- `POST /nudges/events`
- `POST /explanations`
- `POST /outcomes/attempts`

Outputs are advisory and must remain inside the recommendation-only boundary.

### Analytics and Audit

- `GET /analytics/recovery-uplift`
- `GET /analytics/reason-code-performance`
- `POST /handoffs`
- `GET /audit/decisions/{decision_id}`

## Example Risk Request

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

## Error Model

Errors are returned as structured JSON with a stable code, message, and trace ID. Domain errors should not expose stack traces or internals.

Common categories:

- Authentication failure
- Authorization or tenant mismatch
- Missing or conflicting idempotency key
- Consent invalid or inactive
- Validation error
- Rate limit exceeded
- Unsafe action blocked by guardrails

## Contract Maintenance

After changing route signatures, schemas, response models, or tags:

```bash
python scripts/check_openapi.py --write
python scripts/check_openapi.py
```

Commit both code and intentional OpenAPI changes. CI rejects contract drift.
