from sqlalchemy.orm import Session

from app.models.obligation import NudgeEvent, PaymentAttempt, PaymentObligation
from app.models.risk_decision import RiskDecision


class PaymentObligationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, obligation: PaymentObligation) -> PaymentObligation:
        self.db.add(obligation)
        self.db.commit()
        self.db.refresh(obligation)
        return obligation

    def get(self, partner_id: str, obligation_id: str) -> PaymentObligation | None:
        return (
            self.db.query(PaymentObligation)
            .filter(PaymentObligation.partner_id == partner_id, PaymentObligation.obligation_id == obligation_id)
            .first()
        )


class PaymentAttemptRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, attempt: PaymentAttempt) -> PaymentAttempt:
        self.db.add(attempt)
        self.db.commit()
        self.db.refresh(attempt)
        return attempt

    def list_for_partner(self, partner_id: str) -> list[PaymentAttempt]:
        return self.db.query(PaymentAttempt).filter(PaymentAttempt.partner_id == partner_id).all()


class NudgeEventRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, event: NudgeEvent) -> NudgeEvent:
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def list_for_partner(self, partner_id: str) -> list[NudgeEvent]:
        return self.db.query(NudgeEvent).filter(NudgeEvent.partner_id == partner_id).all()


class ObligationAnalyticsRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def decisions(self, partner_id: str) -> list[RiskDecision]:
        return self.db.query(RiskDecision).filter(RiskDecision.partner_id == partner_id).all()

    def attempts(self, partner_id: str) -> list[PaymentAttempt]:
        return self.db.query(PaymentAttempt).filter(PaymentAttempt.partner_id == partner_id).all()

    def nudge_events(self, partner_id: str) -> list[NudgeEvent]:
        return self.db.query(NudgeEvent).filter(NudgeEvent.partner_id == partner_id).all()
