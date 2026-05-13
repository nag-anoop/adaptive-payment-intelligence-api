from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, JSON, ForeignKey, Index, UniqueConstraint
from app.db.base import Base


class PartnerHandoff(Base):
    __tablename__ = "partner_handoffs"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), ForeignKey("partner_tenants.partner_id"), nullable=False, index=True)
    handoff_id = Column(String(128), nullable=False, index=True)
    decision_id = Column(String(128), nullable=False, index=True)
    handoff_payload = Column(JSON, nullable=False)
    status = Column(String(32), nullable=False, default="PENDING", index=True)
    trace_id = Column(String(128), nullable=False, index=True)
    execution_boundary = Column(String(64), nullable=False, default="PARTNER_HANDOFF_REQUIRED")
    requires_user_authorization = Column(String(8), nullable=False, default="true")
    handoff_type = Column(String(64), nullable=False, default="NON_EXECUTION_HANDOFF")
    partner_flow = Column(String(128), nullable=False, default="PARTNER_CONTROLLED_AUTHORIZATION")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("partner_id", "handoff_id", name="uq_handoff_partner_handoff"),
        Index("ix_handoff_partner_decision", "partner_id", "decision_id"),
        Index("ix_handoff_partner_status_created", "partner_id", "status", "created_at"),
    )
