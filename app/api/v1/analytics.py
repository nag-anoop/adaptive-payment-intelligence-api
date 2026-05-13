from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import scoped_partner
from app.db.session import get_db
from app.schemas.obligation import RecoveryUpliftResponse, ReasonCodePerformanceResponse
from app.services.obligation_service import ObligationAnalyticsService

router = APIRouter()


@router.get("/analytics/recovery-uplift", response_model=RecoveryUpliftResponse, tags=["analytics"])
def get_recovery_uplift(
    db: Session = Depends(get_db),
    partner_id: str = Depends(scoped_partner("analytics:read")),
) -> RecoveryUpliftResponse:
    return RecoveryUpliftResponse(**ObligationAnalyticsService(db).recovery_uplift(partner_id))


@router.get("/analytics/reason-code-performance", response_model=ReasonCodePerformanceResponse, tags=["analytics"])
def get_reason_code_performance(
    db: Session = Depends(get_db),
    partner_id: str = Depends(scoped_partner("analytics:read")),
) -> ReasonCodePerformanceResponse:
    return ReasonCodePerformanceResponse(**ObligationAnalyticsService(db).reason_code_performance(partner_id))
