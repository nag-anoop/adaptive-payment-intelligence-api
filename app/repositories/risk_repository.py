from sqlalchemy.orm import Session
from app.models.risk_decision import RiskDecision


class RiskDecisionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, decision: RiskDecision) -> RiskDecision:
        self.db.add(decision)
        self.db.commit()
        self.db.refresh(decision)
        return decision

    def get_by_decision_id(self, decision_id: str, partner_id: str) -> RiskDecision | None:
        return (
            self.db.query(RiskDecision)
            .filter(RiskDecision.decision_id == decision_id, RiskDecision.partner_id == partner_id)
            .first()
        )

    def list_recent(self, partner_id: str, limit: int = 25) -> list[RiskDecision]:
        return (
            self.db.query(RiskDecision)
            .filter(RiskDecision.partner_id == partner_id)
            .order_by(RiskDecision.created_at.desc())
            .limit(limit)
            .all()
        )
