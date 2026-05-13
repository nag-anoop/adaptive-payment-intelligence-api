from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, JSON, String

from app.db.base import Base


class PartnerPolicy(Base):
    __tablename__ = "partner_policies"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), ForeignKey("partner_tenants.partner_id"), nullable=False, index=True)
    policy_version = Column(String(64), nullable=False, default="default")
    allowed_actions = Column(JSON, nullable=False, default=list)
    blocked_actions = Column(JSON, nullable=False, default=list)
    allow_partner_operational_data = Column(String(8), nullable=False, default="false")
    thresholds = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class PartnerBranding(Base):
    __tablename__ = "partner_branding"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), ForeignKey("partner_tenants.partner_id"), nullable=False, index=True)
    brand_name = Column(String(128), nullable=False)
    theme = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
