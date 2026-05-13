import uuid
from app.repositories.audit_repository import AuditRepository
from app.models.audit_event import AuditEvent
from sqlalchemy.orm import Session


class AuditService:
    def __init__(self, db: Session) -> None:
        self.repo = AuditRepository(db)

    def create_event(
        self,
        partner_id: str,
        decision_id: str,
        event_type: str,
        payload: dict,
        trace_id: str | None = None,
        idempotency_key: str | None = None,
        consent_id: str | None = None,
        input_summary: dict | None = None,
        output_summary: dict | None = None,
        policy_version: str | None = None,
        rule_version: str | None = None,
    ) -> AuditEvent:
        audit_id = str(uuid.uuid4())
        event = AuditEvent(
            partner_id=partner_id,
            audit_id=audit_id,
            decision_id=decision_id,
            event_type=event_type,
            event_payload=payload,
            trace_id=trace_id,
            idempotency_key=idempotency_key,
            consent_id=consent_id,
            input_summary=input_summary,
            output_summary=output_summary,
            policy_version=policy_version,
            rule_version=rule_version,
        )
        return self.repo.create(event)
