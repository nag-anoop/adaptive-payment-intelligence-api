from app.core.guardrails import validate_recommendation_actions
from app.core.guardrails import validate_action_is_allowed
from app.core.enums import AllowedAction, BlockedAction
from app.core.errors import ComplianceViolationError
import pytest


def test_validate_recommendation_actions_accepts_valid_actions() -> None:
    allowed = [AllowedAction.NO_ACTION, AllowedAction.SEND_NUDGE]
    validate_recommendation_actions(allowed)


def test_validate_recommendation_actions_rejects_blocked_value_shape() -> None:
    class _FakeAction:
        def __init__(self, value: str) -> None:
            self.value = value

    with pytest.raises(ComplianceViolationError):
        validate_recommendation_actions([_FakeAction("EXECUTE_PAYMENT")])  # type: ignore[arg-type]


def test_validate_action_is_allowed_accepts_non_blocked_action() -> None:
    validate_action_is_allowed(
        AllowedAction.SEND_NUDGE,
        [BlockedAction.EXECUTE_PAYMENT, BlockedAction.DEBIT_ACCOUNT],
    )
