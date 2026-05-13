from datetime import datetime, date

from pydantic import BaseModel, Field

from app.core.enums import (
    Channel,
    ConsentStatus,
    MandateStatus,
    NudgeEventType,
    ObligationType,
    PaymentCategory,
    PaymentOutcomeStatus,
)


class PaymentObligationRiskRequest(BaseModel):
    decision_id: str = Field(..., min_length=3, max_length=128)
    obligation_id: str = Field(..., min_length=3, max_length=128)
    obligation_type: ObligationType
    user_ref: str = Field(..., min_length=3, max_length=128)
    amount: float = Field(..., gt=0)
    currency: str = Field(default="INR", min_length=3, max_length=8)
    due_date: date
    payment_category: PaymentCategory
    mandate_status: MandateStatus = MandateStatus.NOT_APPLICABLE
    available_balance: float | None = Field(default=None, ge=0)
    upcoming_outflows: float | None = Field(default=None, ge=0)
    expected_inflows: list[dict] = Field(default_factory=list)
    expected_outflows: list[dict] = Field(default_factory=list)
    historical_features: dict | None = None
    consent_id: str = Field(..., min_length=3, max_length=128)
    consent_status: ConsentStatus
    metadata: dict | None = None


class PaymentObligationRiskResponse(BaseModel):
    decision_id: str
    obligation_id: str
    obligation_type: str
    risk_score: float
    risk_level: str
    confidence_score: float
    reason_codes: list[str]
    recommendation: str
    execution_boundary: str
    requires_user_authorization: bool
    audit_id: str
    trace_id: str
    risk_driver_breakdown: dict
    rule_version: str


class PaymentAttemptRecordRequest(BaseModel):
    attempt_id: str = Field(..., min_length=3, max_length=128)
    obligation_id: str = Field(..., min_length=3, max_length=128)
    decision_id: str | None = Field(default=None, min_length=3, max_length=128)
    attempted_at: datetime
    amount: float = Field(..., gt=0)
    currency: str = Field(default="INR", min_length=3, max_length=8)
    status: PaymentOutcomeStatus
    failure_reason: str | None = Field(default=None, max_length=128)
    metadata: dict | None = None


class PaymentAttemptRecordResponse(BaseModel):
    attempt_id: str
    obligation_id: str
    status: str
    trace_id: str


class NudgeEventRecordRequest(BaseModel):
    event_id: str = Field(..., min_length=3, max_length=128)
    nudge_id: str | None = Field(default=None, max_length=128)
    decision_id: str = Field(..., min_length=3, max_length=128)
    obligation_id: str | None = Field(default=None, max_length=128)
    event_type: NudgeEventType
    channel: Channel
    occurred_at: datetime
    metadata: dict | None = None


class NudgeEventRecordResponse(BaseModel):
    event_id: str
    decision_id: str
    event_type: str
    trace_id: str


class RecoveryUpliftResponse(BaseModel):
    total_attempts: int
    nudged_attempts: int
    non_nudged_attempts: int
    nudged_success_rate: float
    non_nudged_success_rate: float
    estimated_uplift: float


class ReasonCodePerformanceResponse(BaseModel):
    reason_codes: list[dict]
