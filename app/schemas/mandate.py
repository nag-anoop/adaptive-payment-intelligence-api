from pydantic import BaseModel, Field
from app.core.enums import PaymentCategory, ConsentStatus
from datetime import date


class MandateRiskRequest(BaseModel):
    decision_id: str = Field(..., min_length=3, max_length=128)
    mandate_ref: str = Field(..., min_length=3, max_length=128)
    user_ref: str = Field(..., min_length=3, max_length=128)
    amount: float = Field(..., gt=0)
    currency: str = Field(..., min_length=3, max_length=8)
    due_date: date
    payment_category: PaymentCategory
    available_balance: float | None = Field(default=None, ge=0)
    upcoming_outflows: float | None = Field(default=None, ge=0)
    consent_id: str = Field(..., min_length=3, max_length=128)
    consent_status: ConsentStatus
    metadata: dict | None = None


class MandateRiskResponse(BaseModel):
    decision_id: str
    risk_score: float
    risk_level: str
    reason_codes: list[str]
    recommendation: str
    execution_boundary: str
    requires_user_authorization: bool
    audit_id: str
    trace_id: str
    risk_driver_breakdown: dict
    rule_version: str


class RiskDecisionSummary(BaseModel):
    decision_id: str
    mandate_ref: str
    user_ref: str
    risk_score: float
    risk_level: str
    reason_codes: list[str]
    recommendation: str
    execution_boundary: str
    trace_id: str
    risk_driver_breakdown: dict | None = None
    rule_version: str
    created_at: str
