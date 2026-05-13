# API Specification

Base URL (local): `http://localhost:8000/api/v1`

## Authentication and headers

Protected endpoints require:

- `X-Partner-Id: <partner_id>`
- `X-API-Key: <raw_api_key>`
- `X-Idempotency-Key: <unique_key>` for every mutating request

Optional:

- `X-Trace-Id: <client_trace_id>` (if omitted, server generates one)

Response headers include:

- `X-Trace-Id`

## Endpoint catalog

- `GET /health`
- `POST /tenants`
- `GET /tenants/{partner_id}`
- `POST /balances/snapshots`
- `POST /mandates/risk`
- `POST /mandates/batch-risk`
- `POST /obligations/risk`
- `POST /recommendations/payment-action`
- `POST /retries/optimize`
- `POST /nudges/generate`
- `POST /nudges/events`
- `POST /explanations`
- `POST /outcomes/attempts`
- `GET /analytics/recovery-uplift`
- `GET /analytics/reason-code-performance`
- `POST /handoffs`
- `GET /audit/decisions/{decision_id}`
- `GET /metrics`
- `POST /copilot/query`

## 1) Health

### `GET /health`

Purpose:
- Simple service readiness and environment check.

Response example:

```json
{
  "status": "ok",
  "environment": "local",
  "version": "0.1.0"
}
```

## 2) Tenant management

### `POST /tenants`

Purpose:
- Register a bank tenant and optional initial API key.

Request body:

```json
{
  "partner_id": "BANK_001",
  "name": "Demo Bank",
  "partner_type": "BANK",
  "branding": {
    "brand_name": "Demo Bank",
    "primary_color": "#004C8F"
  },
  "policy": {
    "allowed_actions": ["NO_ACTION", "SEND_NUDGE", "RECOMMEND_ADD_FUNDS"]
  },
  "api_key": "demo-api-key-1234"
}
```

Response body:

```json
{
  "partner_id": "BANK_001",
  "name": "Demo Bank",
  "partner_type": "BANK",
  "status": "ACTIVE",
  "branding": {
    "brand_name": "Demo Bank",
    "primary_color": "#004C8F"
  },
  "policy": {
    "allowed_actions": ["NO_ACTION", "SEND_NUDGE", "RECOMMEND_ADD_FUNDS"]
  }
}
```

### `GET /tenants/{partner_id}`

Purpose:
- Fetch tenant profile and active configuration.

Response:
- Same schema as `POST /tenants` response.

## 3) Risk scoring and recommendations

### `POST /balances/snapshots`

Purpose:
- Ingest a sanitized, bank-owned or explicitly consented balance summary. APIX does not fetch bank data directly and does not assume third parties can see raw payer balance.

Required headers:
- `X-Partner-Id`
- `X-API-Key`
- `X-Idempotency-Key`

Request body:

```json
{
  "user_ref": "USER_001",
  "consent_id": "CONSENT_DEMO_001",
  "available_balance": 15000,
  "upcoming_outflows": 2000,
  "currency": "INR",
  "observed_at": "2026-05-02T10:00:00Z",
  "freshness_seconds": 3600,
  "source": "PARTNER_PROVIDED"
}
```

Later `/mandates/risk` requests may omit `available_balance`; APIX will use the latest fresh bank-owned or consented snapshot for the same user and currency.

### `POST /mandates/risk`

Purpose:
- Validate consent, score mandate risk, generate recommendation, and create audit event for the bank-owned customer journey.

Required headers:
- `X-Partner-Id`
- `X-API-Key`

Request body:

```json
{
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
  "consent_status": "ACTIVE",
  "metadata": {
    "source": "partner-backend"
  }
}
```

Response body:

```json
{
  "decision_id": "DECISION_123",
  "risk_score": 0.025,
  "risk_level": "LOW",
  "reason_codes": ["LOW_RISK_SUFFICIENT_BALANCE"],
  "recommendation": "NO_ACTION",
  "execution_boundary": "RECOMMENDATION_ONLY",
  "requires_user_authorization": true,
  "audit_id": "5136855f-1a7c-4390-82ba-7ad90354d260",
  "trace_id": "83634d19-3ab4-4091-8d35-e4e4ab437564",
  "risk_driver_breakdown": {
    "balance_gap_score": 0.0,
    "upcoming_outflow_score": 0.0,
    "amount_volatility_score": 0.1666666667
  },
  "rule_version": "v1"
}
```

### `POST /recommendations/payment-action`

Purpose:
- Return recommendation contract for an existing decision. Banks can use this to drive customer-facing action inside the bank app or approved channels.

Required headers:
- `X-Partner-Id`
- `X-API-Key`

Request body:

```json
{
  "decision_id": "DECISION_123",
  "payment_category": "UTILITY",
  "amount": 2500,
  "currency": "INR",
  "mandate_ref": "MANDATE_001",
  "user_ref": "USER_001",
  "metadata": {
    "source": "partner-backend"
  }
}
```

### `POST /mandates/batch-risk`

Scores up to 100 mandate inputs and returns aggregate value-at-risk plus per-mandate decisions. This is recommendation-only and does not initiate collections. It is intended for bank-side portfolio, operations, and customer communication workflows.

### `POST /obligations/risk`

Purpose:
- Score non-mandate and mandate-like obligations with a common contract: EMI, insurance premium, subscription renewal, invoice collection, credit card due, utility bill, rent, education fee, and other due payments.
- Return a confidence score so the bank can distinguish strong evidence from limited-history or stale-data decisions.

Request body:

```json
{
  "decision_id": "DECISION_OBLIGATION_001",
  "obligation_id": "OBLIGATION_001",
  "obligation_type": "INSURANCE_PREMIUM",
  "user_ref": "USER_001",
  "amount": 9000,
  "currency": "INR",
  "due_date": "2026-05-11",
  "payment_category": "INSURANCE",
  "mandate_status": "ACTIVE",
  "available_balance": 3000,
  "upcoming_outflows": 1000,
  "historical_features": {
    "attempt_count": 4,
    "failure_count": 1
  },
  "consent_id": "CONSENT_DEMO_001",
  "consent_status": "ACTIVE"
}
```

Response body:

```json
{
  "decision_id": "DECISION_OBLIGATION_001",
  "obligation_id": "OBLIGATION_001",
  "obligation_type": "INSURANCE_PREMIUM",
  "risk_score": 0.89,
  "risk_level": "HIGH",
  "confidence_score": 0.8,
  "reason_codes": ["BALANCE_BELOW_MANDATE_AMOUNT"],
  "recommendation": "SEND_NUDGE",
  "execution_boundary": "USER_AUTHORIZATION_REQUIRED_IN_PARTNER_FLOW",
  "requires_user_authorization": true,
  "audit_id": "5136855f-1a7c-4390-82ba-7ad90354d260",
  "trace_id": "83634d19-3ab4-4091-8d35-e4e4ab437564",
  "risk_driver_breakdown": {},
  "rule_version": "v1"
}
```

### `POST /retries/optimize`

Returns a retry time window recommendation for a decision and risk level. The response includes `execution_boundary: RECOMMENDATION_ONLY`. This is a secondary module for bank or partner recovery workflows after a debit attempt fails.

### `POST /nudges/generate`

Generates safe template-based nudge copy for `END_USER`, `BANK_OPS`, `COMPLIANCE`, or `BANK_ADMIN`. Nudge text is blocked if it implies payment execution, raw balance disclosure to unauthorized third parties, or credential collection.

### `POST /nudges/events`

Records nudge lifecycle events such as `GENERATED`, `SENT`, `OPENED`, and `ACTED_UPON`. Use this after the bank app, bank notification service, or approved channel records delivery or engagement.

Request body:

```json
{
  "event_id": "NUDGE_EVENT_001",
  "nudge_id": "NUDGE_001",
  "decision_id": "DECISION_OBLIGATION_001",
  "obligation_id": "OBLIGATION_001",
  "event_type": "SENT",
  "channel": "IN_APP",
  "occurred_at": "2026-05-09T12:00:00Z"
}
```

### `POST /explanations`

Returns an audience-specific explanation for an existing decision. Banks can use this to explain customer, operations, or compliance outcomes without exposing raw payment data to unauthorized third parties.

### `POST /outcomes/attempts`

Records the observed outcome of a bank-owned or regulated payment attempt. APIX does not execute the payment; this endpoint captures what happened so recovery and reason-code performance can be measured.

Request body:

```json
{
  "attempt_id": "ATTEMPT_001",
  "obligation_id": "OBLIGATION_001",
  "decision_id": "DECISION_OBLIGATION_001",
  "attempted_at": "2026-05-09T12:05:00Z",
  "amount": 9000,
  "currency": "INR",
  "status": "SUCCEEDED"
}
```

### `GET /analytics/recovery-uplift`

Returns nudged versus non-nudged success rates and estimated uplift from observed attempts. Requires `analytics:read`.

### `GET /analytics/reason-code-performance`

Returns reason-code level decision counts plus observed successes and failures. Use this to find which risk drivers are predictive and which need calibration. Requires `analytics:read`.

### `POST /copilot/query`

Available only when `ENABLE_LANGGRAPH_COPILOT=true`. The copilot summarizes stored decisions and deterministic policy search results; it cannot execute actions or override guardrails.

### `GET /metrics`

Returns Prometheus-style in-process counters. Requires an admin-scoped credential.

Response body:

```text
# HELP apix_internal_counter APIX in-process counters
# TYPE apix_internal_counter counter
apix_requests_total{method="GET",path="/api/v1/health"} 12
# HELP apix_request_duration_seconds APIX request duration in seconds
# TYPE apix_request_duration_seconds histogram
apix_request_duration_seconds_bucket{le="0.05",method="GET",path="/api/v1/health",status="200"} 12
```

Prometheus scrapes the internal bearer-token endpoint `GET /internal/metrics`; that route is intentionally excluded from public OpenAPI.

## 4) Bank handoff and audit

### `POST /handoffs`

Purpose:
- Create handoff payload for downstream partner workflows and record audit event.

Required headers:
- `X-Partner-Id`
- `X-API-Key`

Request body:

```json
{
  "decision_id": "DECISION_123",
  "handoff_payload": {
    "recommended_action": "SEND_NUDGE",
    "notes": "Notify user about upcoming debit"
  }
}
```

Response body:

```json
{
  "handoff_id": "79e0a350-69fe-4093-bc6f-0b1a730775bb",
  "decision_id": "DECISION_123",
  "status": "PENDING",
  "trace_id": "eb41b14e-e002-4c0f-b504-669732dfcbcc"
}
```

### `GET /audit/decisions/{decision_id}`

Purpose:
- Retrieve event timeline for a decision.

Required headers:
- `X-Partner-Id`
- `X-API-Key`

Response body:

```json
{
  "partner_id": "BANK_001",
  "decision_id": "DECISION_123",
  "audit_trail": [
    {
      "audit_id": "5136855f-1a7c-4390-82ba-7ad90354d260",
      "decision_id": "DECISION_123",
      "event_type": "RISK_DECISION_CREATED",
      "event_payload": {
        "mandate_ref": "MANDATE_001",
        "risk_score": 0.025,
        "risk_level": "LOW",
        "reason_codes": ["LOW_RISK_SUFFICIENT_BALANCE"]
      },
      "created_at": "2026-05-01T18:35:11.297918"
    }
  ]
}
```

## Error model

Standard error shape:

```json
{
  "error": "Validation error message",
  "details": null,
  "code": "VALIDATION_ERROR",
  "trace_id": "54b2f800-6273-465d-87e1-33d1219bb148"
}
```

Common error codes:

- `AUTHENTICATION_ERROR`
- `TENANT_ACCESS_DENIED`
- `CONSENT_VALIDATION_ERROR`
- `VALIDATION_ERROR`
- `MISSING_IDEMPOTENCY_KEY`
- `IDEMPOTENCY_CONFLICT`
- `RATE_LIMIT_EXCEEDED`
- `INTERNAL_SERVER_ERROR`

## cURL quickstart

```bash
PARTNER_ID="BANK_001"
API_KEY="demo-api-key-1234"
BASE="http://localhost:8000/api/v1"

curl -sS "$BASE/health"

curl -sS -X POST "$BASE/mandates/risk" \
  -H "Content-Type: application/json" \
  -H "X-Partner-Id: $PARTNER_ID" \
  -H "X-API-Key: $API_KEY" \
  -H "X-Idempotency-Key: demo-risk-001" \
  -d '{
    "decision_id":"DECISION_SAMPLE_001",
    "mandate_ref":"MANDATE_SAMPLE_001",
    "user_ref":"USER_SAMPLE_001",
    "amount":2500,
    "currency":"INR",
    "due_date":"2026-05-05",
    "payment_category":"UTILITY",
    "available_balance":15000,
    "upcoming_outflows":2000,
    "consent_id":"CONSENT_DEMO_001",
    "consent_status":"ACTIVE"
  }'
```
