from datetime import date

from pydantic import BaseModel, Field

from app.core.enums import Audience, Channel, ConsentStatus, PaymentCategory, RiskLevel


class BatchMandateItem(BaseModel):
    decision_id: str = Field(..., min_length=3, max_length=128)
    mandate_ref: str = Field(..., min_length=3, max_length=128)
    user_ref: str = Field(..., min_length=3, max_length=128)
    amount: float = Field(..., gt=0)
    currency: str = Field(default="INR", min_length=3, max_length=8)
    due_date: date
    payment_category: PaymentCategory
    available_balance: float = Field(..., ge=0)
    upcoming_outflows: float = Field(0.0, ge=0)
    consent_id: str = Field(..., min_length=3, max_length=128)
    consent_status: ConsentStatus


class BatchRiskRequest(BaseModel):
    mandates: list[BatchMandateItem] = Field(..., min_length=1, max_length=100)


class BatchRiskResponse(BaseModel):
    count: int
    high_risk_count: int
    value_at_risk: float
    decisions: list[dict]
    trace_id: str


class RetryOptimizeRequest(BaseModel):
    decision_id: str = Field(..., min_length=3, max_length=128)
    risk_level: RiskLevel
    amount: float = Field(..., gt=0)
    metadata: dict | None = None


class RetryOptimizeResponse(BaseModel):
    decision_id: str
    recommended_action: str
    retry_after: str
    retry_before: str
    reason_codes: list[str]
    expected_recovery_uplift: float
    execution_boundary: str
    requires_user_authorization: bool
    trace_id: str


class NudgeGenerateRequest(BaseModel):
    decision_id: str = Field(..., min_length=3, max_length=128)
    risk_level: RiskLevel
    audience: Audience = Audience.END_USER
    channel: Channel = Channel.IN_APP
    amount: float | None = Field(default=None, gt=0)
    partner_name: str | None = Field(default=None, max_length=128)


class NudgeGenerateResponse(BaseModel):
    nudge_id: str
    decision_id: str
    audience: str
    channel: str
    message: str
    execution_boundary: str
    requires_user_authorization: bool
    trace_id: str


class ExplanationRequest(BaseModel):
    decision_id: str = Field(..., min_length=3, max_length=128)
    audience: Audience = Audience.END_USER


class ExplanationResponse(BaseModel):
    decision_id: str
    risk_score: float
    risk_level: str
    reason_codes: list[str]
    execution_boundary: str
    requires_user_authorization: bool
    audience: str
    explanation: str
    trace_id: str


class CopilotQueryRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=1000)


class CopilotQueryResponse(BaseModel):
    answer: str
    sources: dict
    execution_boundary: str
    requires_user_authorization: bool
    trace_id: str
