# Entity Relationship Diagram

This ER diagram focuses on the production value path: bank tenancy, authentication, consent, balance context, risk decisions, audit, nudges, handoffs, outcomes, analytics, and optional knowledge/copilot storage.

```mermaid
erDiagram
    PARTNER_TENANTS {
        int id PK
        string partner_id UK
        string name
        string partner_type
        string status
        text branding
        text policy
        datetime created_at
        datetime updated_at
    }

    API_CREDENTIALS {
        int id PK
        string partner_id FK
        string api_key_hash
        string status
        json scopes
        int rate_limit_per_minute
        datetime created_at
        datetime rotated_at
    }

    CONSENT_CONTEXTS {
        int id PK
        string partner_id FK
        string user_ref
        string consent_id
        string status
        string scope
        json metadata_json
        datetime created_at
    }

    BALANCE_SNAPSHOTS {
        int id PK
        string partner_id FK
        string user_ref
        string consent_id
        float available_balance
        float upcoming_outflows
        string currency
        string source
        int freshness_seconds
        json metadata_json
        datetime observed_at
        datetime created_at
    }

    RISK_DECISIONS {
        int id PK
        string partner_id FK
        string decision_id
        string mandate_ref
        string user_ref
        string obligation_id
        string obligation_type
        float risk_score
        float confidence_score
        string risk_level
        json reason_codes
        string recommendation
        string execution_boundary
        string audit_id
        string trace_id
        json risk_driver_breakdown
        string rule_version
        string policy_version
        boolean requires_user_authorization
        datetime created_at
    }

    AUDIT_EVENTS {
        int id PK
        string partner_id FK
        string audit_id UK
        string decision_id
        string event_type
        json event_payload
        string trace_id
        string idempotency_key
        string consent_id
        json input_summary
        json output_summary
        string policy_version
        string rule_version
        datetime created_at
    }

    IDEMPOTENCY_RECORDS {
        int id PK
        string partner_id FK
        string endpoint
        string idempotency_key
        string request_hash
        json response_body
        string status
        datetime created_at
        datetime updated_at
    }

    PAYMENT_OBLIGATIONS {
        int id PK
        string partner_id FK
        string obligation_id
        string obligation_type
        string user_ref
        float amount
        string currency
        datetime due_date
        string category
        string mandate_status
        json metadata_json
        datetime created_at
    }

    PAYMENT_ATTEMPTS {
        int id PK
        string partner_id FK
        string attempt_id
        string obligation_id
        string decision_id
        datetime attempted_at
        float amount
        string currency
        string status
        string failure_reason
        json metadata_json
        datetime created_at
    }

    NUDGES {
        int id PK
        string partner_id FK
        string nudge_id
        string decision_id
        string audience
        string channel
        text message
        datetime created_at
    }

    NUDGE_EVENTS {
        int id PK
        string partner_id FK
        string event_id
        string nudge_id
        string decision_id
        string obligation_id
        string event_type
        string channel
        datetime occurred_at
        json metadata_json
        datetime created_at
    }

    PARTNER_HANDOFFS {
        int id PK
        string partner_id FK
        string handoff_id
        string decision_id
        json handoff_payload
        string status
        string trace_id
        string execution_boundary
        string requires_user_authorization
        string handoff_type
        string partner_flow
        datetime created_at
        datetime updated_at
    }

    PARTNER_POLICIES {
        int id PK
        string partner_id FK
        string policy_version
        json allowed_actions
        json blocked_actions
        string allow_partner_operational_data
        json thresholds
        datetime created_at
    }

    PARTNER_BRANDING {
        int id PK
        string partner_id FK
        string brand_name
        json theme
        datetime created_at
    }

    MANDATE_INPUTS {
        int id PK
        string partner_id FK
        string decision_id
        json payload
        datetime created_at
    }

    KNOWLEDGE_DOCUMENTS {
        int id PK
        string partner_id
        string document_id
        string title
        string source
        text content
        datetime created_at
    }

    KNOWLEDGE_CHUNKS {
        int id PK
        string partner_id
        string document_id
        string chunk_id
        text text
        json embedding
        float score_hint
        datetime created_at
    }

    COPILOT_CONVERSATIONS {
        int id PK
        string partner_id
        string conversation_id
        datetime created_at
    }

    COPILOT_MESSAGES {
        int id PK
        string partner_id
        string conversation_id
        string role
        text content
        datetime created_at
    }

    PARTNER_TENANTS ||--o{ API_CREDENTIALS : authenticates
    PARTNER_TENANTS ||--o{ CONSENT_CONTEXTS : owns
    PARTNER_TENANTS ||--o{ BALANCE_SNAPSHOTS : receives
    PARTNER_TENANTS ||--o{ RISK_DECISIONS : produces
    PARTNER_TENANTS ||--o{ AUDIT_EVENTS : audits
    PARTNER_TENANTS ||--o{ IDEMPOTENCY_RECORDS : deduplicates
    PARTNER_TENANTS ||--o{ PAYMENT_OBLIGATIONS : tracks
    PARTNER_TENANTS ||--o{ PAYMENT_ATTEMPTS : reports
    PARTNER_TENANTS ||--o{ NUDGES : generates
    PARTNER_TENANTS ||--o{ NUDGE_EVENTS : records
    PARTNER_TENANTS ||--o{ PARTNER_HANDOFFS : hands_off
    PARTNER_TENANTS ||--o{ PARTNER_POLICIES : configures
    PARTNER_TENANTS ||--o{ PARTNER_BRANDING : brands
    PARTNER_TENANTS ||--o{ MANDATE_INPUTS : stores

    CONSENT_CONTEXTS ||--o{ BALANCE_SNAPSHOTS : authorizes
    CONSENT_CONTEXTS ||--o{ RISK_DECISIONS : authorizes

    PAYMENT_OBLIGATIONS ||--o{ RISK_DECISIONS : evaluated_by
    PAYMENT_OBLIGATIONS ||--o{ PAYMENT_ATTEMPTS : attempted_as
    PAYMENT_OBLIGATIONS ||--o{ NUDGE_EVENTS : nudged_for

    RISK_DECISIONS ||--o{ AUDIT_EVENTS : has_timeline
    RISK_DECISIONS ||--o{ NUDGES : drives
    RISK_DECISIONS ||--o{ NUDGE_EVENTS : linked_to
    RISK_DECISIONS ||--o{ PAYMENT_ATTEMPTS : measured_by
    RISK_DECISIONS ||--o{ PARTNER_HANDOFFS : creates
    RISK_DECISIONS ||--o{ MANDATE_INPUTS : sourced_from

    NUDGES ||--o{ NUDGE_EVENTS : lifecycle

    KNOWLEDGE_DOCUMENTS ||--o{ KNOWLEDGE_CHUNKS : chunked_into
    COPILOT_CONVERSATIONS ||--o{ COPILOT_MESSAGES : contains
```

## Important Database Design Notes

- `partner_id` is the primary tenant boundary across business tables.
- Business identifiers such as `decision_id`, `attempt_id`, `event_id`, `handoff_id`, and `nudge_id` are tenant-scoped.
- `idempotency_records(partner_id, endpoint, idempotency_key)` prevents duplicate mutating operations under retry/concurrency.
- `risk_decisions` is the central decision table.
- `audit_events` is the compliance timeline.
- `payment_attempts` and `nudge_events` close the measurement loop for recovery analytics and future ML.
- Knowledge and copilot tables are optional AI/RAG support tables, not the source of truth for payment decisions.
