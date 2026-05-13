"""initial schema

Revision ID: 20260502_0001
Revises:
Create Date: 2026-05-02
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260502_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    from app.db.base import Base
    from app.models.api_credential import ApiCredential
    from app.models.audit_event import AuditEvent
    from app.models.balance_snapshot import BalanceSnapshot
    from app.models.obligation import NudgeEvent, PaymentAttempt, PaymentObligation
    from app.models.consent_context import ConsentContext
    from app.models.idempotency_record import IdempotencyRecord
    from app.models.intelligence import (
        CopilotConversation,
        CopilotMessage,
        KnowledgeChunk,
        KnowledgeDocument,
        MandateInput,
        Nudge,
    )
    from app.models.partner_handoff import PartnerHandoff
    from app.models.partner_tenant import PartnerTenant
    from app.models.policy import PartnerBranding, PartnerPolicy
    from app.models.risk_decision import RiskDecision

    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    from app.db.base import Base
    from app.models.api_credential import ApiCredential
    from app.models.audit_event import AuditEvent
    from app.models.balance_snapshot import BalanceSnapshot
    from app.models.obligation import NudgeEvent, PaymentAttempt, PaymentObligation
    from app.models.consent_context import ConsentContext
    from app.models.idempotency_record import IdempotencyRecord
    from app.models.intelligence import (
        CopilotConversation,
        CopilotMessage,
        KnowledgeChunk,
        KnowledgeDocument,
        MandateInput,
        Nudge,
    )
    from app.models.partner_handoff import PartnerHandoff
    from app.models.partner_tenant import PartnerTenant
    from app.models.policy import PartnerBranding, PartnerPolicy
    from app.models.risk_decision import RiskDecision

    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
