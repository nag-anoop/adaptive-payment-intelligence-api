import hashlib
import hmac
from dataclasses import dataclass
from typing import Callable

from fastapi import Depends, Header
from sqlalchemy.orm import Session
from app.config import settings
from app.db.session import get_db
from app.repositories.credential_repository import ApiCredentialRepository
from app.core.errors import AuthenticationError, AuthorizationError, TenantAccessDeniedError


DEFAULT_SCOPES = [
    "tenant:write",
    "risk:read",
    "risk:write",
    "recommendation:write",
    "handoff:write",
    "audit:read",
    "nudge:write",
    "explanation:write",
    "admin:write",
    "copilot:write",
    "balance:write",
    "outcome:write",
    "analytics:read",
]


@dataclass(frozen=True)
class PartnerContext:
    partner_id: str
    scopes: list[str]
    rate_limit_per_minute: int


def compute_api_key_hash(api_key: str, salt: str) -> str:
    return hmac.new(salt.encode(), api_key.encode(), hashlib.sha256).hexdigest()


def get_partner_context(
    x_api_key: str = Header(..., alias="X-API-Key"),
    x_partner_id: str = Header(..., alias="X-Partner-Id"),
    db: Session = Depends(get_db),
) -> PartnerContext:
    if not x_api_key or not x_partner_id:
        raise AuthenticationError("Missing X-API-Key or X-Partner-Id")

    credential = ApiCredentialRepository(db).get_active_by_partner(x_partner_id)
    if credential is None:
        raise AuthenticationError("Invalid partner credentials")

    expected_hash = compute_api_key_hash(x_api_key, settings.api_key_salt.get_secret_value())
    if not hmac.compare_digest(expected_hash, str(credential.api_key_hash)):
        raise AuthenticationError("Invalid API key")

    if credential.partner_id != x_partner_id:
        raise TenantAccessDeniedError("Partner ID mismatch")

    scopes = credential.scopes or DEFAULT_SCOPES
    rate_limit = int(credential.rate_limit_per_minute or settings.default_rate_limit_per_minute)
    return PartnerContext(partner_id=x_partner_id, scopes=list(scopes), rate_limit_per_minute=rate_limit)


def get_authenticated_partner(context: PartnerContext = Depends(get_partner_context)) -> str:
    return context.partner_id


def require_scope(scope: str) -> Callable[[PartnerContext], str]:
    def _require(context: PartnerContext = Depends(get_partner_context)) -> str:
        if "*" not in context.scopes and scope not in context.scopes:
            raise AuthorizationError(f"Missing required scope: {scope}")
        return context.partner_id

    return _require
