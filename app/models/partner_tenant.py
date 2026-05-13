from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text
from app.db.base import Base


class PartnerTenant(Base):
    __tablename__ = "partner_tenants"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(128), nullable=False)
    partner_type = Column(String(32), nullable=False)
    status = Column(String(32), nullable=False, default="ACTIVE", index=True)
    branding = Column(Text, nullable=True)
    policy = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
