from datetime import datetime
from sqlalchemy import Boolean, Column, Integer, String, DateTime, Float, JSON, ForeignKey, Index, UniqueConstraint
from app.db.base import Base


class RiskDecision(Base):
    __tablename__ = "risk_decisions"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), ForeignKey("partner_tenants.partner_id"), nullable=False, index=True)
    decision_id = Column(String(128), nullable=False, index=True)
    mandate_ref = Column(String(128), nullable=False, index=True)
    user_ref = Column(String(128), nullable=False, index=True)
    obligation_id = Column(String(128), nullable=True, index=True)
    obligation_type = Column(String(64), nullable=True, index=True)
    risk_score = Column(Float, nullable=False)
    confidence_score = Column(Float, nullable=False, default=0.5)
    risk_level = Column(String(32), nullable=False, index=True)
    reason_codes = Column(JSON, nullable=False)
    recommendation = Column(String(128), nullable=False)
    execution_boundary = Column(String(64), nullable=False)
    audit_id = Column(String(128), nullable=False, index=True)
    trace_id = Column(String(128), nullable=False, index=True)
    risk_driver_breakdown = Column(JSON, nullable=True)
    rule_version = Column(String(64), nullable=False, default="v1")
    policy_version = Column(String(64), nullable=False, default="default")
    requires_user_authorization = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("partner_id", "decision_id", name="uq_risk_partner_decision"),
        Index("ix_risk_partner_created", "partner_id", "created_at"),
        Index("ix_risk_partner_user", "partner_id", "user_ref"),
        Index("ix_risk_partner_mandate", "partner_id", "mandate_ref"),
        Index("ix_risk_partner_level_created", "partner_id", "risk_level", "created_at"),
        Index("ix_risk_partner_obligation", "partner_id", "obligation_id"),
    )
