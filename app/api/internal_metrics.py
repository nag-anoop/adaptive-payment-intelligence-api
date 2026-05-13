import secrets

from fastapi import APIRouter, Header, Response

from app.config import settings
from app.core.errors import AuthenticationError
from app.services.metrics_service import MetricsService

router = APIRouter(include_in_schema=False)


@router.get("/internal/metrics")
def scrape_metrics(authorization: str | None = Header(default=None)) -> Response:
    expected = f"Bearer {settings.metrics_scrape_token.get_secret_value()}"
    if authorization is None or not secrets.compare_digest(authorization, expected):
        raise AuthenticationError("Invalid metrics scrape token")
    return Response(content=MetricsService.as_prometheus(), media_type="text/plain; version=0.0.4")
