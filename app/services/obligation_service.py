from datetime import date, datetime, timezone
import uuid

from sqlalchemy.orm import Session

from app.core.enums import ExecutionBoundary, MandateStatus, PaymentOutcomeStatus
from app.models.audit_event import AuditEvent
from app.models.obligation import NudgeEvent, PaymentAttempt, PaymentObligation
from app.models.risk_decision import RiskDecision
from app.repositories.audit_repository import AuditRepository
from app.repositories.obligation_repository import (
    NudgeEventRepository,
    ObligationAnalyticsRepository,
    PaymentAttemptRepository,
    PaymentObligationRepository,
)
from app.repositories.risk_repository import RiskDecisionRepository
from app.services.balance_service import BalanceSnapshotService
from app.services.recommendation_engine import RecommendationEngine
from app.services.risk_engine import RiskEngine


class PaymentObligationRiskService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def score(self, partner_id: str, payload: dict, trace_id: str, idempotency_key: str | None = None) -> dict:
        enriched = dict(payload)
        enriched["mandate_ref"] = payload["obligation_id"]
        if enriched.get("available_balance") is None:
            snapshot = BalanceSnapshotService(self.db).latest_valid_for_user(partner_id, payload["user_ref"], payload["currency"])
            enriched["available_balance"] = float(snapshot.available_balance)
            enriched["upcoming_outflows"] = float(snapshot.upcoming_outflows)
            enriched["balance_observed_at"] = snapshot.observed_at.isoformat()
        if enriched.get("upcoming_outflows") is None:
            enriched["upcoming_outflows"] = 0.0

        risk_result = RiskEngine().score_mandate(enriched)
        confidence = self.confidence_score(enriched)
        if confidence < 0.7 and "LOW_CONFIDENCE_LIMITED_HISTORY" not in risk_result["reason_codes"]:
            risk_result["reason_codes"].append("LOW_CONFIDENCE_LIMITED_HISTORY")
        if enriched.get("mandate_status") in {
            MandateStatus.EXPIRED.value,
            MandateStatus.REVOKED.value,
            MandateStatus.PAUSED.value,
            MandateStatus.LIMIT_EXCEEDED.value,
        }:
            risk_result["reason_codes"].append(f"MANDATE_STATUS_{enriched['mandate_status']}")

        recommendation = RecommendationEngine().recommend(risk_result["risk_level"], payload["payment_category"])
        if enriched.get("mandate_status") != MandateStatus.ACTIVE.value and enriched.get("mandate_status") != MandateStatus.NOT_APPLICABLE.value:
            recommendation["execution_boundary"] = ExecutionBoundary.USER_AUTHORIZATION_REQUIRED_IN_PARTNER_FLOW
            recommendation["requires_user_authorization"] = True

        try:
            obligation = PaymentObligation(
                partner_id=partner_id,
                obligation_id=payload["obligation_id"],
                obligation_type=payload["obligation_type"],
                user_ref=payload["user_ref"],
                amount=payload["amount"],
                currency=payload["currency"],
                due_date=_parse_datetime(payload["due_date"]),
                category=payload["payment_category"],
                mandate_status=payload["mandate_status"],
                metadata_json=payload.get("metadata"),
            )
            PaymentObligationRepository(self.db).create(obligation)
        except Exception:
            self.db.rollback()

        audit = AuditEvent(
            partner_id=partner_id,
            audit_id=str(uuid.uuid4()),
            decision_id=payload["decision_id"],
            event_type="OBLIGATION_RISK_DECISION_CREATED",
            event_payload={
                "obligation_id": payload["obligation_id"],
                "risk_level": risk_result["risk_level"].value,
                "confidence_score": confidence,
                "reason_codes": risk_result["reason_codes"],
            },
            trace_id=trace_id,
            idempotency_key=idempotency_key,
            consent_id=payload["consent_id"],
            output_summary={"risk_level": risk_result["risk_level"].value, "confidence_score": confidence},
            rule_version=risk_result["rule_version"],
        )
        AuditRepository(self.db).create(audit)
        decision = RiskDecision(
            partner_id=partner_id,
            decision_id=payload["decision_id"],
            mandate_ref=payload["obligation_id"],
            obligation_id=payload["obligation_id"],
            obligation_type=payload["obligation_type"],
            user_ref=payload["user_ref"],
            risk_score=risk_result["risk_score"],
            confidence_score=confidence,
            risk_level=risk_result["risk_level"].value,
            reason_codes=risk_result["reason_codes"],
            recommendation=recommendation["recommendation"],
            execution_boundary=recommendation["execution_boundary"].value,
            audit_id=str(audit.audit_id),
            trace_id=trace_id,
            risk_driver_breakdown=risk_result["risk_driver_breakdown"],
            rule_version=risk_result["rule_version"],
            requires_user_authorization=recommendation["requires_user_authorization"],
        )
        RiskDecisionRepository(self.db).create(decision)
        return {
            "risk_result": risk_result,
            "recommendation": recommendation,
            "confidence_score": confidence,
            "audit_id": str(audit.audit_id),
        }

    def confidence_score(self, payload: dict) -> float:
        score = 0.45
        if payload.get("available_balance") is not None:
            score += 0.15
        if payload.get("balance_observed_at"):
            score += 0.10
        if payload.get("expected_inflows") or payload.get("expected_outflows"):
            score += 0.10
        history = payload.get("historical_features") or {}
        if history.get("attempt_count", 0) > 0 or history.get("failure_count", 0) > 0:
            score += 0.12
        if payload.get("mandate_status") and payload.get("mandate_status") != MandateStatus.NOT_APPLICABLE.value:
            score += 0.08
        return round(min(score, 0.95), 4)


class PaymentOutcomeService:
    def __init__(self, db: Session) -> None:
        self.repo = PaymentAttemptRepository(db)

    def record_attempt(self, partner_id: str, payload: dict) -> PaymentAttempt:
        payload["attempted_at"] = _parse_datetime(payload["attempted_at"])
        attempt = PaymentAttempt(partner_id=partner_id, metadata_json=payload.pop("metadata", None), **payload)
        return self.repo.create(attempt)


class NudgeEventService:
    def __init__(self, db: Session) -> None:
        self.repo = NudgeEventRepository(db)

    def record_event(self, partner_id: str, payload: dict) -> NudgeEvent:
        payload["occurred_at"] = _parse_datetime(payload["occurred_at"])
        event = NudgeEvent(partner_id=partner_id, metadata_json=payload.pop("metadata", None), **payload)
        return self.repo.create(event)


class ObligationAnalyticsService:
    def __init__(self, db: Session) -> None:
        self.repo = ObligationAnalyticsRepository(db)

    def recovery_uplift(self, partner_id: str) -> dict:
        attempts = self.repo.attempts(partner_id)
        nudged_decisions = {event.decision_id for event in self.repo.nudge_events(partner_id)}
        nudged = [attempt for attempt in attempts if attempt.decision_id in nudged_decisions]
        non_nudged = [attempt for attempt in attempts if attempt.decision_id not in nudged_decisions]
        nudged_rate = self.success_rate(nudged)
        non_nudged_rate = self.success_rate(non_nudged)
        return {
            "total_attempts": len(attempts),
            "nudged_attempts": len(nudged),
            "non_nudged_attempts": len(non_nudged),
            "nudged_success_rate": nudged_rate,
            "non_nudged_success_rate": non_nudged_rate,
            "estimated_uplift": round(nudged_rate - non_nudged_rate, 4),
        }

    def reason_code_performance(self, partner_id: str) -> dict:
        attempts_by_decision = {attempt.decision_id: attempt for attempt in self.repo.attempts(partner_id) if attempt.decision_id}
        stats: dict[str, dict] = {}
        for decision in self.repo.decisions(partner_id):
            attempt = attempts_by_decision.get(decision.decision_id)
            for reason in decision.reason_codes or []:
                bucket = stats.setdefault(reason, {"reason_code": reason, "decisions": 0, "failures": 0, "successes": 0})
                bucket["decisions"] += 1
                if attempt and attempt.status == PaymentOutcomeStatus.SUCCEEDED.value:
                    bucket["successes"] += 1
                if attempt and attempt.status == PaymentOutcomeStatus.FAILED.value:
                    bucket["failures"] += 1
        return {"reason_codes": sorted(stats.values(), key=lambda item: item["decisions"], reverse=True)}

    def success_rate(self, attempts: list[PaymentAttempt]) -> float:
        if not attempts:
            return 0.0
        successes = sum(1 for attempt in attempts if attempt.status == PaymentOutcomeStatus.SUCCEEDED.value)
        return round(successes / len(attempts), 4)


def _parse_datetime(value: datetime | date | str) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, date):
        parsed = datetime.combine(value, datetime.min.time())
    else:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is not None:
        return parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed
