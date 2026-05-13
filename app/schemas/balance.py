from datetime import datetime

from pydantic import BaseModel, Field


class BalanceSnapshotIngestRequest(BaseModel):
    user_ref: str = Field(..., min_length=3, max_length=128)
    consent_id: str = Field(..., min_length=3, max_length=128)
    available_balance: float = Field(..., ge=0)
    upcoming_outflows: float = Field(default=0.0, ge=0)
    currency: str = Field(default="INR", min_length=3, max_length=8)
    observed_at: datetime
    source: str = Field(default="PARTNER_PROVIDED", max_length=64)
    freshness_seconds: int = Field(default=900, ge=60, le=86400)
    metadata: dict | None = None


class BalanceSnapshotResponse(BaseModel):
    snapshot_id: int
    user_ref: str
    consent_id: str
    available_balance: float
    upcoming_outflows: float
    currency: str
    observed_at: str
    source: str
    freshness_seconds: int
    trace_id: str
