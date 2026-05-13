import json
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.enums import AllowedAction, BlockedAction
from app.core.errors import PolicyViolationError
from app.repositories.tenant_repository import TenantRepository


@dataclass(frozen=True)
class TenantPolicy:
    version: str
    allowed_actions: list[str]
    blocked_actions: list[str]
    allow_partner_operational_data: bool


class TenantPolicyService:
    def __init__(self, db: Session) -> None:
        self.repo = TenantRepository(db)

    def get_policy(self, partner_id: str) -> TenantPolicy:
        tenant = self.repo.get_by_partner_id(partner_id)
        raw_policy = {}
        if tenant and tenant.policy:
            raw_policy = json.loads(tenant.policy)
        return TenantPolicy(
            version=str(raw_policy.get("version", "default")),
            allowed_actions=list(raw_policy.get("allowed_actions", [action.value for action in AllowedAction])),
            blocked_actions=list(raw_policy.get("blocked_actions", [action.value for action in BlockedAction])),
            allow_partner_operational_data=bool(raw_policy.get("allow_partner_operational_data", False)),
        )

    def ensure_allowed(self, partner_id: str, action: str) -> None:
        policy = self.get_policy(partner_id)
        if action in policy.blocked_actions or action not in policy.allowed_actions:
            raise PolicyViolationError(f"Action {action} is not allowed by tenant policy")


class DataMinimizationChecker:
    SENSITIVE_KEYS = {"upi_pin", "pin", "cvv", "card_number", "bank_password", "password"}

    def validate_payload(self, payload: dict) -> None:
        lowered = {str(key).lower() for key in payload.keys()}
        blocked = sorted(lowered.intersection(self.SENSITIVE_KEYS))
        if blocked:
            raise PolicyViolationError(f"Sensitive fields are not allowed: {', '.join(blocked)}")
