"""market readiness schema patch

Revision ID: 20260509_0002
Revises: 20260502_0001
Create Date: 2026-05-09 00:02:00.000000
"""

from typing import Sequence, Union

from alembic import op


revision: str = "20260509_0002"
down_revision: Union[str, None] = "20260502_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE api_credentials ADD COLUMN IF NOT EXISTS scopes JSON NOT NULL DEFAULT '[\"*\"]'::json")
    op.execute("ALTER TABLE api_credentials ADD COLUMN IF NOT EXISTS rate_limit_per_minute INTEGER NOT NULL DEFAULT 120")

    op.execute("ALTER TABLE risk_decisions ADD COLUMN IF NOT EXISTS obligation_id VARCHAR(128)")
    op.execute("ALTER TABLE risk_decisions ADD COLUMN IF NOT EXISTS obligation_type VARCHAR(64)")
    op.execute("ALTER TABLE risk_decisions ADD COLUMN IF NOT EXISTS confidence_score DOUBLE PRECISION NOT NULL DEFAULT 0.5")
    op.execute("ALTER TABLE risk_decisions ADD COLUMN IF NOT EXISTS policy_version VARCHAR(64) NOT NULL DEFAULT 'default'")
    op.execute("ALTER TABLE risk_decisions ADD COLUMN IF NOT EXISTS requires_user_authorization BOOLEAN NOT NULL DEFAULT false")

    op.execute("ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS trace_id VARCHAR(128)")
    op.execute("ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS idempotency_key VARCHAR(128)")
    op.execute("ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS consent_id VARCHAR(128)")
    op.execute("ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS input_summary JSON")
    op.execute("ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS output_summary JSON")
    op.execute("ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS policy_version VARCHAR(64)")
    op.execute("ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS rule_version VARCHAR(64)")

    op.execute("ALTER TABLE partner_handoffs ADD COLUMN IF NOT EXISTS execution_boundary VARCHAR(64) NOT NULL DEFAULT 'PARTNER_HANDOFF_REQUIRED'")
    op.execute("ALTER TABLE partner_handoffs ADD COLUMN IF NOT EXISTS requires_user_authorization VARCHAR(8) NOT NULL DEFAULT 'true'")
    op.execute("ALTER TABLE partner_handoffs ADD COLUMN IF NOT EXISTS handoff_type VARCHAR(64) NOT NULL DEFAULT 'NON_EXECUTION_HANDOFF'")
    op.execute("ALTER TABLE partner_handoffs ADD COLUMN IF NOT EXISTS partner_flow VARCHAR(128) NOT NULL DEFAULT 'PARTNER_CONTROLLED_AUTHORIZATION'")

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS payment_obligations (
            id SERIAL PRIMARY KEY,
            partner_id VARCHAR(64) NOT NULL REFERENCES partner_tenants(partner_id),
            obligation_id VARCHAR(128) NOT NULL,
            obligation_type VARCHAR(64) NOT NULL,
            user_ref VARCHAR(128) NOT NULL,
            amount DOUBLE PRECISION NOT NULL,
            currency VARCHAR(8) NOT NULL DEFAULT 'INR',
            due_date TIMESTAMP WITHOUT TIME ZONE NOT NULL,
            category VARCHAR(64) NOT NULL,
            mandate_status VARCHAR(64) NOT NULL DEFAULT 'NOT_APPLICABLE',
            metadata_json JSON,
            created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS payment_attempts (
            id SERIAL PRIMARY KEY,
            partner_id VARCHAR(64) NOT NULL REFERENCES partner_tenants(partner_id),
            attempt_id VARCHAR(128) NOT NULL UNIQUE,
            obligation_id VARCHAR(128) NOT NULL,
            decision_id VARCHAR(128),
            attempted_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
            amount DOUBLE PRECISION NOT NULL,
            currency VARCHAR(8) NOT NULL DEFAULT 'INR',
            status VARCHAR(32) NOT NULL,
            failure_reason VARCHAR(128),
            metadata_json JSON,
            created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS nudge_events (
            id SERIAL PRIMARY KEY,
            partner_id VARCHAR(64) NOT NULL REFERENCES partner_tenants(partner_id),
            event_id VARCHAR(128) NOT NULL UNIQUE,
            nudge_id VARCHAR(128),
            decision_id VARCHAR(128) NOT NULL,
            obligation_id VARCHAR(128),
            event_type VARCHAR(32) NOT NULL,
            channel VARCHAR(64) NOT NULL,
            occurred_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
            metadata_json JSON,
            created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT now()
        )
        """
    )

    indexes = [
        "CREATE INDEX IF NOT EXISTS ix_risk_decisions_obligation_id ON risk_decisions (obligation_id)",
        "CREATE INDEX IF NOT EXISTS ix_risk_decisions_obligation_type ON risk_decisions (obligation_type)",
        "CREATE INDEX IF NOT EXISTS ix_audit_events_trace_id ON audit_events (trace_id)",
        "CREATE INDEX IF NOT EXISTS ix_audit_events_idempotency_key ON audit_events (idempotency_key)",
        "CREATE INDEX IF NOT EXISTS ix_audit_events_consent_id ON audit_events (consent_id)",
        "CREATE INDEX IF NOT EXISTS ix_obligation_partner_obligation ON payment_obligations (partner_id, obligation_id)",
        "CREATE INDEX IF NOT EXISTS ix_obligation_partner_user_due ON payment_obligations (partner_id, user_ref, due_date)",
        "CREATE INDEX IF NOT EXISTS ix_payment_obligations_partner_id ON payment_obligations (partner_id)",
        "CREATE INDEX IF NOT EXISTS ix_payment_obligations_obligation_id ON payment_obligations (obligation_id)",
        "CREATE INDEX IF NOT EXISTS ix_payment_obligations_obligation_type ON payment_obligations (obligation_type)",
        "CREATE INDEX IF NOT EXISTS ix_payment_obligations_user_ref ON payment_obligations (user_ref)",
        "CREATE INDEX IF NOT EXISTS ix_payment_obligations_due_date ON payment_obligations (due_date)",
        "CREATE INDEX IF NOT EXISTS ix_attempt_partner_obligation ON payment_attempts (partner_id, obligation_id)",
        "CREATE INDEX IF NOT EXISTS ix_attempt_partner_decision ON payment_attempts (partner_id, decision_id)",
        "CREATE INDEX IF NOT EXISTS ix_payment_attempts_partner_id ON payment_attempts (partner_id)",
        "CREATE INDEX IF NOT EXISTS ix_payment_attempts_attempt_id ON payment_attempts (attempt_id)",
        "CREATE INDEX IF NOT EXISTS ix_payment_attempts_obligation_id ON payment_attempts (obligation_id)",
        "CREATE INDEX IF NOT EXISTS ix_payment_attempts_decision_id ON payment_attempts (decision_id)",
        "CREATE INDEX IF NOT EXISTS ix_payment_attempts_attempted_at ON payment_attempts (attempted_at)",
        "CREATE INDEX IF NOT EXISTS ix_payment_attempts_status ON payment_attempts (status)",
        "CREATE INDEX IF NOT EXISTS ix_nudge_event_partner_decision ON nudge_events (partner_id, decision_id)",
        "CREATE INDEX IF NOT EXISTS ix_nudge_event_partner_obligation ON nudge_events (partner_id, obligation_id)",
        "CREATE INDEX IF NOT EXISTS ix_nudge_events_partner_id ON nudge_events (partner_id)",
        "CREATE INDEX IF NOT EXISTS ix_nudge_events_event_id ON nudge_events (event_id)",
        "CREATE INDEX IF NOT EXISTS ix_nudge_events_nudge_id ON nudge_events (nudge_id)",
        "CREATE INDEX IF NOT EXISTS ix_nudge_events_decision_id ON nudge_events (decision_id)",
        "CREATE INDEX IF NOT EXISTS ix_nudge_events_obligation_id ON nudge_events (obligation_id)",
        "CREATE INDEX IF NOT EXISTS ix_nudge_events_event_type ON nudge_events (event_type)",
        "CREATE INDEX IF NOT EXISTS ix_nudge_events_occurred_at ON nudge_events (occurred_at)",
    ]
    for statement in indexes:
        op.execute(statement)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS nudge_events")
    op.execute("DROP TABLE IF EXISTS payment_attempts")
    op.execute("DROP TABLE IF EXISTS payment_obligations")
