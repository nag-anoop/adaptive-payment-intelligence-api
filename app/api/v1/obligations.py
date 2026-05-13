from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.dependencies import idempotency_key, replay_or_store_response, scoped_partner
from app.db.session import get_db
from app.schemas.obligation import (
    NudgeEventRecordRequest,
    NudgeEventRecordResponse,
    PaymentAttemptRecordRequest,
    PaymentAttemptRecordResponse,
    PaymentObligationRiskRequest,
    PaymentObligationRiskResponse,
)
from app.services.consent_validator import ConsentValidator
from app.services.metrics_service import MetricsService
from app.services.obligation_service import NudgeEventService, PaymentObligationRiskService, PaymentOutcomeService

router = APIRouter()


@router.post("/obligations/risk", response_model=PaymentObligationRiskResponse, tags=["obligations"])
def score_obligation_risk(
    request: PaymentObligationRiskRequest,
    request_obj: Request,
    db: Session = Depends(get_db),
    partner_id: str = Depends(scoped_partner("risk:write")),
    idem_key: str = Depends(idempotency_key),
) -> PaymentObligationRiskResponse:
    def _build() -> PaymentObligationRiskResponse:
        ConsentValidator(db).validate(partner_id, request.consent_id)
        payload = request.model_dump(mode="json")
        result = PaymentObligationRiskService(db).score(partner_id, payload, request_obj.state.trace_id, idem_key)
        risk_result = result["risk_result"]
        MetricsService.increment("risk_decisions_total", {"partner_id": partner_id, "risk_level": risk_result["risk_level"].value})
        recommendation = result["recommendation"]
        return PaymentObligationRiskResponse(
            decision_id=request.decision_id,
            obligation_id=request.obligation_id,
            obligation_type=request.obligation_type.value,
            risk_score=risk_result["risk_score"],
            risk_level=risk_result["risk_level"].value,
            confidence_score=result["confidence_score"],
            reason_codes=risk_result["reason_codes"],
            recommendation=recommendation["recommendation"],
            execution_boundary=recommendation["execution_boundary"].value,
            requires_user_authorization=recommendation["requires_user_authorization"],
            audit_id=result["audit_id"],
            trace_id=request_obj.state.trace_id,
            risk_driver_breakdown=risk_result["risk_driver_breakdown"],
            rule_version=risk_result["rule_version"],
        )

    return replay_or_store_response(db, partner_id, "/obligations/risk", idem_key, request, _build)


@router.post("/outcomes/attempts", response_model=PaymentAttemptRecordResponse, tags=["outcomes"])
def record_payment_attempt(
    request: PaymentAttemptRecordRequest,
    request_obj: Request,
    db: Session = Depends(get_db),
    partner_id: str = Depends(scoped_partner("outcome:write")),
    idem_key: str = Depends(idempotency_key),
) -> PaymentAttemptRecordResponse:
    def _build() -> PaymentAttemptRecordResponse:
        attempt = PaymentOutcomeService(db).record_attempt(partner_id, request.model_dump(mode="json"))
        return PaymentAttemptRecordResponse(
            attempt_id=str(attempt.attempt_id),
            obligation_id=str(attempt.obligation_id),
            status=str(attempt.status),
            trace_id=request_obj.state.trace_id,
        )

    return replay_or_store_response(db, partner_id, "/outcomes/attempts", idem_key, request, _build)


@router.post("/nudges/events", response_model=NudgeEventRecordResponse, tags=["nudges"])
def record_nudge_event(
    request: NudgeEventRecordRequest,
    request_obj: Request,
    db: Session = Depends(get_db),
    partner_id: str = Depends(scoped_partner("nudge:write")),
    idem_key: str = Depends(idempotency_key),
) -> NudgeEventRecordResponse:
    def _build() -> NudgeEventRecordResponse:
        event = NudgeEventService(db).record_event(partner_id, request.model_dump(mode="json"))
        return NudgeEventRecordResponse(
            event_id=str(event.event_id),
            decision_id=str(event.decision_id),
            event_type=str(event.event_type),
            trace_id=request_obj.state.trace_id,
        )

    return replay_or_store_response(db, partner_id, "/nudges/events", idem_key, request, _build)
