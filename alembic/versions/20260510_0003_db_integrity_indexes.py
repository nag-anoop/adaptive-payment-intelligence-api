"""database integrity and tenant-scoped indexes

Revision ID: 20260510_0003
Revises: 20260509_0002
Create Date: 2026-05-10 00:03:00.000000
"""

from typing import Sequence, Union

from alembic import op


revision: str = "20260510_0003"
down_revision: Union[str, None] = "20260509_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    statements = [
        "ALTER TABLE consent_contexts DROP CONSTRAINT IF EXISTS consent_contexts_consent_id_key",
        "ALTER TABLE risk_decisions DROP CONSTRAINT IF EXISTS risk_decisions_decision_id_key",
        "ALTER TABLE payment_attempts DROP CONSTRAINT IF EXISTS payment_attempts_attempt_id_key",
        "ALTER TABLE nudge_events DROP CONSTRAINT IF EXISTS nudge_events_event_id_key",
        "ALTER TABLE nudges DROP CONSTRAINT IF EXISTS nudges_nudge_id_key",
        "ALTER TABLE knowledge_documents DROP CONSTRAINT IF EXISTS knowledge_documents_document_id_key",
        "ALTER TABLE knowledge_chunks DROP CONSTRAINT IF EXISTS knowledge_chunks_chunk_id_key",
        "ALTER TABLE copilot_conversations DROP CONSTRAINT IF EXISTS copilot_conversations_conversation_id_key",
        "ALTER TABLE partner_handoffs DROP CONSTRAINT IF EXISTS partner_handoffs_handoff_id_key",
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'uq_idempotency_partner_endpoint_key'
            ) THEN
                ALTER TABLE idempotency_records
                ADD CONSTRAINT uq_idempotency_partner_endpoint_key
                UNIQUE (partner_id, endpoint, idempotency_key);
            END IF;
        END $$;
        """,
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'uq_consent_partner_consent'
            ) THEN
                ALTER TABLE consent_contexts
                ADD CONSTRAINT uq_consent_partner_consent
                UNIQUE (partner_id, consent_id);
            END IF;
        END $$;
        """,
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'uq_risk_partner_decision'
            ) THEN
                ALTER TABLE risk_decisions
                ADD CONSTRAINT uq_risk_partner_decision
                UNIQUE (partner_id, decision_id);
            END IF;
        END $$;
        """,
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'uq_attempt_partner_attempt'
            ) THEN
                ALTER TABLE payment_attempts
                ADD CONSTRAINT uq_attempt_partner_attempt
                UNIQUE (partner_id, attempt_id);
            END IF;
        END $$;
        """,
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'uq_nudge_event_partner_event'
            ) THEN
                ALTER TABLE nudge_events
                ADD CONSTRAINT uq_nudge_event_partner_event
                UNIQUE (partner_id, event_id);
            END IF;
        END $$;
        """,
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'uq_nudge_partner_nudge'
            ) THEN
                ALTER TABLE nudges
                ADD CONSTRAINT uq_nudge_partner_nudge
                UNIQUE (partner_id, nudge_id);
            END IF;
        END $$;
        """,
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'uq_knowledge_document_partner_document'
            ) THEN
                ALTER TABLE knowledge_documents
                ADD CONSTRAINT uq_knowledge_document_partner_document
                UNIQUE (partner_id, document_id);
            END IF;
        END $$;
        """,
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'uq_knowledge_chunk_partner_chunk'
            ) THEN
                ALTER TABLE knowledge_chunks
                ADD CONSTRAINT uq_knowledge_chunk_partner_chunk
                UNIQUE (partner_id, chunk_id);
            END IF;
        END $$;
        """,
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'uq_copilot_conversation_partner_conversation'
            ) THEN
                ALTER TABLE copilot_conversations
                ADD CONSTRAINT uq_copilot_conversation_partner_conversation
                UNIQUE (partner_id, conversation_id);
            END IF;
        END $$;
        """,
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'uq_handoff_partner_handoff'
            ) THEN
                ALTER TABLE partner_handoffs
                ADD CONSTRAINT uq_handoff_partner_handoff
                UNIQUE (partner_id, handoff_id);
            END IF;
        END $$;
        """,
        "CREATE INDEX IF NOT EXISTS ix_consent_partner_user ON consent_contexts (partner_id, user_ref)",
        "CREATE INDEX IF NOT EXISTS ix_idempotency_partner_endpoint_key ON idempotency_records (partner_id, endpoint, idempotency_key)",
        "CREATE INDEX IF NOT EXISTS ix_risk_partner_level_created ON risk_decisions (partner_id, risk_level, created_at)",
        "CREATE INDEX IF NOT EXISTS ix_risk_partner_obligation ON risk_decisions (partner_id, obligation_id)",
        "CREATE INDEX IF NOT EXISTS ix_attempt_partner_status_time ON payment_attempts (partner_id, status, attempted_at)",
        "CREATE INDEX IF NOT EXISTS ix_nudge_event_partner_type_time ON nudge_events (partner_id, event_type, occurred_at)",
        "CREATE INDEX IF NOT EXISTS ix_nudge_partner_decision ON nudges (partner_id, decision_id)",
        "CREATE INDEX IF NOT EXISTS ix_knowledge_chunk_partner_document ON knowledge_chunks (partner_id, document_id)",
        "CREATE INDEX IF NOT EXISTS ix_handoff_partner_decision ON partner_handoffs (partner_id, decision_id)",
        "CREATE INDEX IF NOT EXISTS ix_handoff_partner_status_created ON partner_handoffs (partner_id, status, created_at)",
    ]
    for statement in statements:
        op.execute(statement)


def downgrade() -> None:
    statements = [
        "ALTER TABLE partner_handoffs DROP CONSTRAINT IF EXISTS uq_handoff_partner_handoff",
        "ALTER TABLE copilot_conversations DROP CONSTRAINT IF EXISTS uq_copilot_conversation_partner_conversation",
        "ALTER TABLE knowledge_chunks DROP CONSTRAINT IF EXISTS uq_knowledge_chunk_partner_chunk",
        "ALTER TABLE knowledge_documents DROP CONSTRAINT IF EXISTS uq_knowledge_document_partner_document",
        "ALTER TABLE nudges DROP CONSTRAINT IF EXISTS uq_nudge_partner_nudge",
        "ALTER TABLE nudge_events DROP CONSTRAINT IF EXISTS uq_nudge_event_partner_event",
        "ALTER TABLE payment_attempts DROP CONSTRAINT IF EXISTS uq_attempt_partner_attempt",
        "ALTER TABLE risk_decisions DROP CONSTRAINT IF EXISTS uq_risk_partner_decision",
        "ALTER TABLE consent_contexts DROP CONSTRAINT IF EXISTS uq_consent_partner_consent",
        "ALTER TABLE idempotency_records DROP CONSTRAINT IF EXISTS uq_idempotency_partner_endpoint_key",
    ]
    for statement in statements:
        op.execute(statement)
