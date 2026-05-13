from fastapi import APIRouter, Depends, Response

from app.api.dependencies import scoped_partner
from app.services.metrics_service import MetricsService

router = APIRouter()


@router.get("/metrics", tags=["metrics"])
def get_metrics(partner_id: str = Depends(scoped_partner("admin:write"))) -> Response:
    MetricsService.increment("metrics_reads_total", {"partner_id": partner_id})
    return Response(content=MetricsService.as_prometheus(), media_type="text/plain; version=0.0.4")
