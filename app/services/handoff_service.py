import uuid
from sqlalchemy.orm import Session
from app.repositories.audit_repository import AuditRepository
from app.models.partner_handoff import PartnerHandoff
from app.models.audit_event import AuditEvent


class HandoffService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.audit_repo = AuditRepository(db)

    def create_handoff(
        self,
        partner_id: str,
        decision_id: str,
        handoff_payload: dict,
        trace_id: str,
        idempotency_key: str | None = None,
    ) -> PartnerHandoff:
        handoff_id = str(uuid.uuid4())
        handoff = PartnerHandoff(
            partner_id=partner_id,
            handoff_id=handoff_id,
            decision_id=decision_id,
            handoff_payload=handoff_payload,
            status="PENDING",
            trace_id=trace_id,
            execution_boundary="PARTNER_HANDOFF_REQUIRED",
            requires_user_authorization="true",
            handoff_type="NON_EXECUTION_HANDOFF",
            partner_flow="PARTNER_CONTROLLED_AUTHORIZATION",
        )
        try:
            self.db.add(handoff)
            self.audit_repo.create(
                AuditEvent(
                    partner_id=partner_id,
                    audit_id=str(uuid.uuid4()),
                    decision_id=decision_id,
                    event_type="PARTNER_HANDOFF_CREATED",
                    event_payload={"handoff_id": handoff_id, "payload": handoff_payload},
                    trace_id=trace_id,
                    idempotency_key=idempotency_key,
                )
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        self.db.refresh(handoff)
        return handoff
