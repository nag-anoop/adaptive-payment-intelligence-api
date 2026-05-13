from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from app.schemas.mandate import MandateRiskRequest, MandateRiskResponse, RiskDecisionSummary
from app.db.session import get_db
from app.api.dependencies import idempotency_key, replay_or_store_response, scoped_partner
from app.services.consent_validator import ConsentValidator
from app.services.risk_engine import RiskEngine
from app.services.recommendation_engine import RecommendationEngine
from app.services.audit_service import AuditService
from app.services.balance_service import BalanceSnapshotService
from app.repositories.risk_repository import RiskDecisionRepository
from app.models.risk_decision import RiskDecision
from app.schemas.intelligence import BatchRiskRequest, BatchRiskResponse
from app.services.batch_risk_engine import BatchRiskEngine
from app.services.metrics_service import MetricsService

router = APIRouter()


@router.get("/mandates/risk-decisions", response_model=list[RiskDecisionSummary], tags=["mandates"])
def list_recent_risk_decisions(
    limit: int = 25,
    db: Session = Depends(get_db),
    partner_id: str = Depends(scoped_partner("risk:read")),
) -> list[RiskDecisionSummary]:
    decisions = RiskDecisionRepository(db).list_recent(partner_id, min(max(limit, 1), 100))
    return [
        RiskDecisionSummary(
            decision_id=str(decision.decision_id),
            mandate_ref=str(decision.mandate_ref),
            user_ref=str(decision.user_ref),
            risk_score=float(decision.risk_score),
            risk_level=str(decision.risk_level),
            reason_codes=decision.reason_codes or [],
            recommendation=str(decision.recommendation),
            execution_boundary=str(decision.execution_boundary),
            trace_id=str(decision.trace_id),
            risk_driver_breakdown=decision.risk_driver_breakdown,
            rule_version=str(decision.rule_version),
            created_at=decision.created_at.isoformat() if decision.created_at else "",
        )
        for decision in decisions
    ]


@router.post("/mandates/risk", response_model=MandateRiskResponse, tags=["mandates"])
def score_single_mandate_risk(
    request: MandateRiskRequest,
    request_obj: Request,
    db: Session = Depends(get_db),
    partner_id: str = Depends(scoped_partner("risk:write")),
    idem_key: str = Depends(idempotency_key),
) -> MandateRiskResponse:
    def _build() -> MandateRiskResponse:
        ConsentValidator(db).validate(partner_id, request.consent_id)
        risk_payload = request.model_dump()
        if risk_payload.get("available_balance") is None:
            snapshot = BalanceSnapshotService(db).latest_valid_for_user(partner_id, request.user_ref, request.currency)
            risk_payload["available_balance"] = float(snapshot.available_balance)
            risk_payload["upcoming_outflows"] = float(snapshot.upcoming_outflows)
            risk_payload.setdefault("metadata", {})
            risk_payload["metadata"] = {
                **(risk_payload["metadata"] or {}),
                "balance_source": "LATEST_PARTNER_SNAPSHOT",
                "balance_observed_at": snapshot.observed_at.isoformat(),
            }
        if risk_payload.get("upcoming_outflows") is None:
            risk_payload["upcoming_outflows"] = 0.0
        risk_result = RiskEngine().score_mandate(risk_payload)
        MetricsService.increment("risk_decisions_total", {"partner_id": partner_id, "risk_level": risk_result["risk_level"].value})
        recommendation_result = RecommendationEngine().recommend(risk_result["risk_level"], request.payment_category)
        try:
            audit_event = AuditService(db).create_event(
                partner_id=partner_id,
                decision_id=request.decision_id,
                event_type="RISK_DECISION_CREATED",
                payload={
                    "mandate_ref": request.mandate_ref,
                    "risk_score": risk_result["risk_score"],
                    "risk_level": risk_result["risk_level"].value,
                    "reason_codes": risk_result["reason_codes"],
                },
                trace_id=request_obj.state.trace_id,
                idempotency_key=idem_key,
                consent_id=request.consent_id,
                output_summary={"risk_level": risk_result["risk_level"].value},
                rule_version=risk_result["rule_version"],
            )
            audit_id_str = str(audit_event.audit_id)
            decision = RiskDecision(
                partner_id=partner_id,
                decision_id=request.decision_id,
                mandate_ref=request.mandate_ref,
                user_ref=request.user_ref,
                risk_score=risk_result["risk_score"],
                risk_level=risk_result["risk_level"].value,
                reason_codes=risk_result["reason_codes"],
                recommendation=recommendation_result["recommendation"],
                execution_boundary=recommendation_result["execution_boundary"].value,
                audit_id=audit_id_str,
                trace_id=request_obj.state.trace_id,
                risk_driver_breakdown=risk_result["risk_driver_breakdown"],
                rule_version=risk_result["rule_version"],
                requires_user_authorization=recommendation_result["requires_user_authorization"],
            )
            RiskDecisionRepository(db).create(decision)
        except Exception:
            db.rollback()
            raise
        return MandateRiskResponse(
            decision_id=request.decision_id,
            risk_score=risk_result["risk_score"],
            risk_level=risk_result["risk_level"].value,
            reason_codes=risk_result["reason_codes"],
            recommendation=recommendation_result["recommendation"],
            execution_boundary=recommendation_result["execution_boundary"].value,
            requires_user_authorization=recommendation_result["requires_user_authorization"],
            audit_id=audit_id_str,
            trace_id=request_obj.state.trace_id,
            risk_driver_breakdown=risk_result["risk_driver_breakdown"],
            rule_version=risk_result["rule_version"],
        )

    return replay_or_store_response(db, partner_id, "/mandates/risk", idem_key, request, _build)


@router.post("/mandates/batch-risk", response_model=BatchRiskResponse, tags=["mandates"])
def score_batch_mandate_risk(
    request: BatchRiskRequest,
    request_obj: Request,
    db: Session = Depends(get_db),
    partner_id: str = Depends(scoped_partner("risk:write")),
    idem_key: str = Depends(idempotency_key),
) -> BatchRiskResponse:
    def _build() -> BatchRiskResponse:
        for mandate in request.mandates:
            ConsentValidator(db).validate(partner_id, mandate.consent_id)
        result = BatchRiskEngine().score([item.model_dump() for item in request.mandates])
        for decision in result["decisions"]:
            MetricsService.increment("risk_decisions_total", {"partner_id": partner_id, "risk_level": decision["risk_level"]})
        return BatchRiskResponse(**result, trace_id=request_obj.state.trace_id)

    return replay_or_store_response(db, partner_id, "/mandates/batch-risk", idem_key, request, _build)
