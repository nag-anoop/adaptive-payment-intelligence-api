from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from app.schemas.handoff import HandoffRequest, HandoffResponse
from app.db.session import get_db
from app.api.dependencies import idempotency_key, replay_or_store_response, scoped_partner
from app.services.handoff_service import HandoffService

router = APIRouter()


@router.post("/handoffs", response_model=HandoffResponse, tags=["handoffs"])
def create_partner_handoff(
    request: HandoffRequest,
    request_obj: Request,
    db: Session = Depends(get_db),
    partner_id: str = Depends(scoped_partner("handoff:write")),
    idem_key: str = Depends(idempotency_key),
) -> HandoffResponse:
    def _build() -> HandoffResponse:
        handoff = HandoffService(db).create_handoff(
            partner_id=partner_id,
            decision_id=request.decision_id,
            handoff_payload=request.handoff_payload,
            trace_id=request_obj.state.trace_id,
            idempotency_key=idem_key,
        )
        return HandoffResponse(
            handoff_id=str(handoff.handoff_id),
            decision_id=str(handoff.decision_id),
            status=str(handoff.status),
            trace_id=request_obj.state.trace_id,
        )

    return replay_or_store_response(db, partner_id, "/handoffs", idem_key, request, _build)
