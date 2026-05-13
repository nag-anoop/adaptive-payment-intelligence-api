from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from app.schemas.recommendation import RecommendationRequest, RecommendationResponse
from app.db.session import get_db
from app.api.dependencies import idempotency_key, replay_or_store_response, scoped_partner
from app.repositories.risk_repository import RiskDecisionRepository
from app.services.recommendation_engine import RecommendationEngine
from app.core.errors import ValidationError
from app.core.enums import RiskLevel

router = APIRouter()


@router.post("/recommendations/payment-action", response_model=RecommendationResponse, tags=["recommendations"])
def recommend_payment_action(
    request: RecommendationRequest,
    request_obj: Request,
    db: Session = Depends(get_db),
    partner_id: str = Depends(scoped_partner("recommendation:write")),
    idem_key: str = Depends(idempotency_key),
) -> RecommendationResponse:
    def _build() -> RecommendationResponse:
        decision = RiskDecisionRepository(db).get_by_decision_id(request.decision_id, partner_id)
        if decision is None:
            raise ValidationError("Risk decision not found for the provided decision_id")
        risk_level = RiskLevel(decision.risk_level)
        recommendation_result = RecommendationEngine().recommend(risk_level, request.payment_category)
        return RecommendationResponse(
            decision_id=request.decision_id,
            recommendation=recommendation_result["recommendation"],
            allowed_actions=recommendation_result["allowed_actions"],
            execution_boundary=recommendation_result["execution_boundary"].value,
            requires_user_authorization=recommendation_result["requires_user_authorization"],
            trace_id=request_obj.state.trace_id,
        )

    return replay_or_store_response(db, partner_id, "/recommendations/payment-action", idem_key, request, _build)
