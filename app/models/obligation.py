from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Index, Integer, JSON, String, UniqueConstraint

from app.db.base import Base


class PaymentObligation(Base):
    __tablename__ = "payment_obligations"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), ForeignKey("partner_tenants.partner_id"), nullable=False, index=True)
    obligation_id = Column(String(128), nullable=False, index=True)
    obligation_type = Column(String(64), nullable=False, index=True)
    user_ref = Column(String(128), nullable=False, index=True)
    amount = Column(Float, nullable=False)
    currency = Column(String(8), nullable=False, default="INR")
    due_date = Column(DateTime, nullable=False, index=True)
    category = Column(String(64), nullable=False)
    mandate_status = Column(String(64), nullable=False, default="NOT_APPLICABLE")
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_obligation_partner_obligation", "partner_id", "obligation_id"),
        Index("ix_obligation_partner_user_due", "partner_id", "user_ref", "due_date"),
    )


class PaymentAttempt(Base):
    __tablename__ = "payment_attempts"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), ForeignKey("partner_tenants.partner_id"), nullable=False, index=True)
    attempt_id = Column(String(128), nullable=False, index=True)
    obligation_id = Column(String(128), nullable=False, index=True)
    decision_id = Column(String(128), nullable=True, index=True)
    attempted_at = Column(DateTime, nullable=False, index=True)
    amount = Column(Float, nullable=False)
    currency = Column(String(8), nullable=False, default="INR")
    status = Column(String(32), nullable=False, index=True)
    failure_reason = Column(String(128), nullable=True)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("partner_id", "attempt_id", name="uq_attempt_partner_attempt"),
        Index("ix_attempt_partner_obligation", "partner_id", "obligation_id"),
        Index("ix_attempt_partner_decision", "partner_id", "decision_id"),
        Index("ix_attempt_partner_status_time", "partner_id", "status", "attempted_at"),
    )


class NudgeEvent(Base):
    __tablename__ = "nudge_events"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), ForeignKey("partner_tenants.partner_id"), nullable=False, index=True)
    event_id = Column(String(128), nullable=False, index=True)
    nudge_id = Column(String(128), nullable=True, index=True)
    decision_id = Column(String(128), nullable=False, index=True)
    obligation_id = Column(String(128), nullable=True, index=True)
    event_type = Column(String(32), nullable=False, index=True)
    channel = Column(String(64), nullable=False)
    occurred_at = Column(DateTime, nullable=False, index=True)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("partner_id", "event_id", name="uq_nudge_event_partner_event"),
        Index("ix_nudge_event_partner_decision", "partner_id", "decision_id"),
        Index("ix_nudge_event_partner_obligation", "partner_id", "obligation_id"),
        Index("ix_nudge_event_partner_type_time", "partner_id", "event_type", "occurred_at"),
    )
