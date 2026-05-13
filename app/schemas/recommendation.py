from pydantic import BaseModel, Field
from app.core.enums import PaymentCategory


class RecommendationRequest(BaseModel):
    decision_id: str = Field(..., min_length=3, max_length=128)
    payment_category: PaymentCategory
    amount: float = Field(..., gt=0)
    currency: str = Field(..., min_length=3, max_length=8)
    mandate_ref: str = Field(..., min_length=3, max_length=128)
    user_ref: str = Field(..., min_length=3, max_length=128)
    metadata: dict | None = None


class RecommendationResponse(BaseModel):
    decision_id: str
    recommendation: str
    allowed_actions: list[str]
    execution_boundary: str
    requires_user_authorization: bool
    trace_id: str
