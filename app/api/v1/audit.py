from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.schemas.audit import DecisionAuditResponse, AuditEventSchema
from app.db.session import get_db
from app.api.dependencies import scoped_partner
from app.repositories.audit_repository import AuditRepository
from app.core.errors import ValidationError

router = APIRouter()


@router.get("/audit/decisions/{decision_id}", response_model=DecisionAuditResponse, tags=["audit"])
def get_decision_audit(
    decision_id: str,
    db: Session = Depends(get_db),
    partner_id: str = Depends(scoped_partner("audit:read")),
) -> DecisionAuditResponse:
    audit_list = AuditRepository(db).get_decision_audit(decision_id, partner_id)
    if not audit_list:
        raise ValidationError("Audit records not found")
    
    audit_trail = []
    for event in audit_list:
        audit_trail.append(AuditEventSchema(
            audit_id=str(event.audit_id),
            decision_id=str(event.decision_id),
            event_type=str(event.event_type),
            event_payload=event.event_payload or {},
            created_at=event.created_at.isoformat() if event.created_at else "",
        ))
    
    return DecisionAuditResponse(
        partner_id=partner_id,
        decision_id=decision_id,
        audit_trail=audit_trail,
    )
