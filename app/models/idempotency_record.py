from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, JSON, ForeignKey, UniqueConstraint
from app.db.base import Base


class IdempotencyRecord(Base):
    __tablename__ = "idempotency_records"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), ForeignKey("partner_tenants.partner_id"), nullable=False, index=True)
    endpoint = Column(String(128), nullable=False, index=True)
    idempotency_key = Column(String(128), nullable=False, index=True)
    request_hash = Column(String(128), nullable=False)
    response_body = Column(JSON, nullable=False)
    status = Column(String(32), nullable=False, default="COMPLETED")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("partner_id", "endpoint", "idempotency_key", name="uq_idempotency_partner_endpoint_key"),
    )
