from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Index, Integer, JSON, String

from app.db.base import Base


class BalanceSnapshot(Base):
    __tablename__ = "balance_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), ForeignKey("partner_tenants.partner_id"), nullable=False, index=True)
    user_ref = Column(String(128), nullable=False, index=True)
    consent_id = Column(String(128), nullable=False, index=True)
    available_balance = Column(Float, nullable=False)
    upcoming_outflows = Column(Float, nullable=False, default=0.0)
    currency = Column(String(8), nullable=False, default="INR")
    source = Column(String(64), nullable=False, default="PARTNER_PROVIDED")
    freshness_seconds = Column(Integer, nullable=False, default=900)
    metadata_json = Column(JSON, nullable=True)
    observed_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_balance_partner_user_observed", "partner_id", "user_ref", "observed_at"),
        Index("ix_balance_partner_consent", "partner_id", "consent_id"),
    )
