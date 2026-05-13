from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.dependencies import idempotency_key, replay_or_store_response, scoped_partner
from app.config import settings
from app.core.errors import ValidationError
from app.db.session import get_db
from app.repositories.risk_repository import RiskDecisionRepository
from app.schemas.intelligence import (
    CopilotQueryRequest,
    CopilotQueryResponse,
    ExplanationRequest,
    ExplanationResponse,
    NudgeGenerateRequest,
    NudgeGenerateResponse,
    RetryOptimizeRequest,
    RetryOptimizeResponse,
)
from app.services.copilot_orchestrator import CopilotOrchestrator
from app.services.explainability_service import ExplainabilityService
from app.services.nudge_service import NudgeGenerator
from app.services.retry_optimizer import RetryOptimizer

router = APIRouter()


@router.post("/retries/optimize", response_model=RetryOptimizeResponse, tags=["intelligence"])
def optimize_retry(
    request: RetryOptimizeRequest,
    request_obj: Request,
    db: Session = Depends(get_db),
    partner_id: str = Depends(scoped_partner("risk:write")),
    idem_key: str = Depends(idempotency_key),
) -> RetryOptimizeResponse:
    def _build() -> RetryOptimizeResponse:
        result = RetryOptimizer().recommend(request.risk_level, request.amount, request.metadata)
        return RetryOptimizeResponse(decision_id=request.decision_id, trace_id=request_obj.state.trace_id, **result)

    return replay_or_store_response(db, partner_id, "/retries/optimize", idem_key, request, _build)


@router.post("/nudges/generate", response_model=NudgeGenerateResponse, tags=["intelligence"])
def generate_nudge(
    request: NudgeGenerateRequest,
    request_obj: Request,
    db: Session = Depends(get_db),
    partner_id: str = Depends(scoped_partner("nudge:write")),
    idem_key: str = Depends(idempotency_key),
) -> NudgeGenerateResponse:
    def _build() -> NudgeGenerateResponse:
        result = NudgeGenerator().generate(
            decision_id=request.decision_id,
            risk_level=request.risk_level,
            audience=request.audience,
            channel=request.channel,
            amount=request.amount,
            partner_name=request.partner_name,
        )
        return NudgeGenerateResponse(**result, trace_id=request_obj.state.trace_id)

    return replay_or_store_response(db, partner_id, "/nudges/generate", idem_key, request, _build)


@router.post("/explanations", response_model=ExplanationResponse, tags=["intelligence"])
def explain_decision(
    request: ExplanationRequest,
    request_obj: Request,
    db: Session = Depends(get_db),
    partner_id: str = Depends(scoped_partner("explanation:write")),
    idem_key: str = Depends(idempotency_key),
) -> ExplanationResponse:
    def _build() -> ExplanationResponse:
        decision = RiskDecisionRepository(db).get_by_decision_id(request.decision_id, partner_id)
        if decision is None:
            raise ValidationError("Risk decision not found for the provided decision_id")
        result = ExplainabilityService().explain(decision, request.audience)
        return ExplanationResponse(**result, trace_id=request_obj.state.trace_id)

    return replay_or_store_response(db, partner_id, "/explanations", idem_key, request, _build)


@router.post("/copilot/query", response_model=CopilotQueryResponse, tags=["copilot"])
def query_copilot(
    request: CopilotQueryRequest,
    request_obj: Request,
    db: Session = Depends(get_db),
    partner_id: str = Depends(scoped_partner("copilot:write")),
    idem_key: str = Depends(idempotency_key),
) -> CopilotQueryResponse:
    if not settings.enable_langgraph_copilot:
        raise ValidationError("Copilot is disabled")

    def _build() -> CopilotQueryResponse:
        result = CopilotOrchestrator(db).answer(partner_id, request.query)
        return CopilotQueryResponse(**result, trace_id=request_obj.state.trace_id)

    return replay_or_store_response(db, partner_id, "/copilot/query", idem_key, request, _build)
