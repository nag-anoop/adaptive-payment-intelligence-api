from pydantic import BaseModel
from typing import Any


class AuditEventSchema(BaseModel):
    audit_id: str
    decision_id: str
    event_type: str
    event_payload: Any
    created_at: str


class DecisionAuditResponse(BaseModel):
    partner_id: str
    decision_id: str
    audit_trail: list[AuditEventSchema]
