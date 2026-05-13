from typing import Iterable
from app.core.enums import AllowedAction, BlockedAction
from app.core.errors import ComplianceViolationError


def validate_recommendation_actions(actions: Iterable[AllowedAction]) -> None:
    blocked = [action for action in actions if action.value in BlockedAction._value2member_map_]
    if blocked:
        raise ComplianceViolationError("Blocked actions are not allowed in recommendation responses")


def validate_action_is_allowed(action: AllowedAction, blocked_actions: Iterable[BlockedAction]) -> None:
    if action.value in {blocked.value for blocked in blocked_actions}:
        raise ComplianceViolationError(f"Action {action} is blocked by tenant policy")
