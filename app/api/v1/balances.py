from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.dependencies import idempotency_key, replay_or_store_response, scoped_partner
from app.db.session import get_db
from app.schemas.balance import BalanceSnapshotIngestRequest, BalanceSnapshotResponse
from app.services.balance_service import BalanceSnapshotService
from app.services.consent_validator import ConsentValidator

router = APIRouter()


@router.post("/balances/snapshots", response_model=BalanceSnapshotResponse, tags=["balances"])
def ingest_balance_snapshot(
    request: BalanceSnapshotIngestRequest,
    request_obj: Request,
    db: Session = Depends(get_db),
    partner_id: str = Depends(scoped_partner("balance:write")),
    idem_key: str = Depends(idempotency_key),
) -> BalanceSnapshotResponse:
    def _build() -> BalanceSnapshotResponse:
        ConsentValidator(db).validate(partner_id, request.consent_id)
        snapshot = BalanceSnapshotService(db).ingest(
            partner_id=partner_id,
            user_ref=request.user_ref,
            consent_id=request.consent_id,
            available_balance=request.available_balance,
            upcoming_outflows=request.upcoming_outflows,
            currency=request.currency,
            observed_at=request.observed_at,
            source=request.source,
            freshness_seconds=request.freshness_seconds,
            metadata=request.metadata,
        )
        return BalanceSnapshotResponse(
            snapshot_id=int(snapshot.id),
            user_ref=str(snapshot.user_ref),
            consent_id=str(snapshot.consent_id),
            available_balance=float(snapshot.available_balance),
            upcoming_outflows=float(snapshot.upcoming_outflows),
            currency=str(snapshot.currency),
            observed_at=snapshot.observed_at.isoformat(),
            source=str(snapshot.source),
            freshness_seconds=int(snapshot.freshness_seconds),
            trace_id=request_obj.state.trace_id,
        )

    return replay_or_store_response(db, partner_id, "/balances/snapshots", idem_key, request, _build)
