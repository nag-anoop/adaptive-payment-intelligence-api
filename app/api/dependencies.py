from collections.abc import Callable
from typing import Any

from fastapi import Depends, Header, Request
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.core.errors import MissingIdempotencyKeyError
from app.core.security import PartnerContext, get_partner_context
from app.db.session import get_db
from app.services.idempotency_service import IdempotencyService
from app.services.rate_limit_service import RateLimitService


def rate_limited_partner(context: PartnerContext = Depends(get_partner_context)) -> PartnerContext:
    RateLimitService().allow(context.partner_id, context.rate_limit_per_minute)
    return context


def scoped_partner(scope: str) -> Callable[[PartnerContext], str]:
    def _dependency(context: PartnerContext = Depends(rate_limited_partner)) -> str:
        if "*" not in context.scopes and scope not in context.scopes:
            from app.core.errors import AuthorizationError

            raise AuthorizationError(f"Missing required scope: {scope}")
        return context.partner_id

    return _dependency


def idempotency_key(x_idempotency_key: str | None = Header(None, alias="X-Idempotency-Key")) -> str:
    if not x_idempotency_key:
        raise MissingIdempotencyKeyError()
    return x_idempotency_key


def replay_or_store_response(
    db: Session,
    partner_id: str,
    endpoint: str,
    key: str,
    request_body: Any,
    build_response: Callable[[], Any],
) -> Any:
    if not hasattr(db, "query"):
        return build_response()
    service = IdempotencyService(db)
    replay = service.get_replay_or_conflict(partner_id, endpoint, key, request_body)
    if replay:
        return replay.response_body
    response = build_response()
    response_body = jsonable_encoder(response)
    service.store(partner_id, endpoint, key, request_body, response_body)
    return response


async def enforce_request_size(request: Request) -> None:
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > request.app.state.max_request_bytes:
        from app.core.errors import ValidationError

        raise ValidationError("Request body is too large")
