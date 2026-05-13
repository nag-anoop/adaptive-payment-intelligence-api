from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, JSON, ForeignKey, Index, UniqueConstraint
from app.db.base import Base


class ConsentContext(Base):
    __tablename__ = "consent_contexts"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), ForeignKey("partner_tenants.partner_id"), nullable=False, index=True)
    user_ref = Column(String(128), nullable=False, index=True)
    consent_id = Column(String(128), nullable=False)
    status = Column(String(32), nullable=False)
    scope = Column(String(256), nullable=True)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("partner_id", "consent_id", name="uq_consent_partner_consent"),
        Index("ix_consent_partner_user", "partner_id", "user_ref"),
    )
