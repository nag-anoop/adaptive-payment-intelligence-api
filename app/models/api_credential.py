from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON
from app.db.base import Base


class ApiCredential(Base):
    __tablename__ = "api_credentials"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), ForeignKey("partner_tenants.partner_id"), nullable=False, index=True)
    api_key_hash = Column(String(128), nullable=False)
    status = Column(String(32), nullable=False, default="ACTIVE", index=True)
    scopes = Column(JSON, nullable=False, default=list)
    rate_limit_per_minute = Column(Integer, nullable=False, default=120)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    rotated_at = Column(DateTime, nullable=True)
