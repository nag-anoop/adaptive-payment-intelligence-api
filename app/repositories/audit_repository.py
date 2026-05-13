from sqlalchemy.orm import Session
from app.models.audit_event import AuditEvent


class AuditRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, event: AuditEvent) -> AuditEvent:
        self.db.add(event)
        self.db.flush()
        self.db.refresh(event)
        return event

    def get_decision_audit(self, decision_id: str, partner_id: str) -> list[AuditEvent]:
        return (
            self.db.query(AuditEvent)
            .filter(AuditEvent.decision_id == decision_id, AuditEvent.partner_id == partner_id)
            .order_by(AuditEvent.created_at.asc())
            .all()
        )
