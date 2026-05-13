# Database Design

Alembic is the primary migration path. The initial migration creates tenant, credential, consent, risk, audit, handoff, idempotency, nudge, policy, branding, knowledge, and copilot tables from the SQLAlchemy metadata.

Key tenancy rule: bank-owned data is scoped by `partner_id`. Risk, audit, handoff, consent, knowledge, and idempotency lookups include `partner_id` in repository filters.

Important tables:

- `partner_tenants`: bank tenant profile, branding JSON, and policy JSON.
- `api_credentials`: hashed API keys, scopes, and bank rate limits.
- `consent_contexts`: consent status and scope evidence.
- `risk_decisions`: deterministic scoring output, recommendation, rule version, policy version, trace ID, and audit ID.
- `audit_events`: decision timeline with trace ID, idempotency key, consent ID, and input/output summaries.
- `partner_handoffs`: non-execution handoffs into bank-controlled authorization flows.
- `idempotency_records`: bank, endpoint, key, request hash, and stored response.
- `knowledge_documents` and `knowledge_chunks`: local deterministic embedding search corpus.
- `copilot_conversations` and `copilot_messages`: optional feature-flagged copilot transcript storage.

## Integrity Rules

The database uses tenant-scoped uniqueness for business identifiers. This matters because partners may use overlapping IDs, and one partner's identifier should not block another partner.

Tenant-scoped unique constraints:

- `consent_contexts(partner_id, consent_id)`
- `risk_decisions(partner_id, decision_id)`
- `payment_attempts(partner_id, attempt_id)`
- `nudge_events(partner_id, event_id)`
- `partner_handoffs(partner_id, handoff_id)`
- `nudges(partner_id, nudge_id)`
- `knowledge_documents(partner_id, document_id)`
- `knowledge_chunks(partner_id, chunk_id)`
- `copilot_conversations(partner_id, conversation_id)`

Idempotency is enforced with:

- `idempotency_records(partner_id, endpoint, idempotency_key)`

This prevents duplicate mutating operations under concurrent retry conditions, not only at the application layer.

## Query Path Indexes

Indexes are designed around the common API and analytics access paths:

- latest balance lookup by `partner_id`, `user_ref`, and `observed_at`
- audit timeline by `partner_id` and `decision_id`
- recent risk decisions by `partner_id` and `created_at`
- partner risk filtering by `partner_id`, `risk_level`, and `created_at`
- obligation lookup by `partner_id` and `obligation_id`
- attempt analytics by `partner_id`, `decision_id`, `status`, and `attempted_at`
- nudge analytics by `partner_id`, `decision_id`, `event_type`, and `occurred_at`
- handoff lookup by `partner_id`, `decision_id`, `status`, and `created_at`

`Base.metadata.create_all()` remains available as a local fallback during app startup, but production workflows should run `alembic upgrade head`.
