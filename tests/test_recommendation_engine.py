from app.services.recommendation_engine import RecommendationEngine
from app.core.enums import AllowedAction, ExecutionBoundary, PaymentCategory, RiskLevel


def test_recommendation_engine_low_risk_returns_safe_actions() -> None:
    result = RecommendationEngine().recommend(RiskLevel.LOW, PaymentCategory.UTILITY)

    assert result["recommendation"] == AllowedAction.NO_ACTION.value
    assert result["allowed_actions"] == [
        AllowedAction.NO_ACTION.value,
        AllowedAction.SEND_INFORMATIONAL_CONFIRMATION.value,
    ]
    assert result["execution_boundary"] == ExecutionBoundary.RECOMMENDATION_ONLY


def test_recommendation_engine_medium_risk_returns_nudge_first() -> None:
    result = RecommendationEngine().recommend(RiskLevel.MEDIUM, PaymentCategory.UTILITY)

    assert result["recommendation"] == AllowedAction.SEND_NUDGE.value
    assert result["allowed_actions"] == [
        AllowedAction.SEND_NUDGE.value,
        AllowedAction.RECOMMEND_ADD_FUNDS.value,
    ]
    assert result["execution_boundary"] == ExecutionBoundary.RECOMMENDATION_ONLY


def test_recommendation_engine_high_risk_requires_partner_flow_authorization() -> None:
    result = RecommendationEngine().recommend(RiskLevel.HIGH, PaymentCategory.UTILITY)

    assert result["recommendation"] == AllowedAction.SEND_NUDGE.value
    assert AllowedAction.RECOMMEND_RETRY_AFTER_WINDOW.value in result["allowed_actions"]
    assert result["execution_boundary"] == ExecutionBoundary.USER_AUTHORIZATION_REQUIRED_IN_PARTNER_FLOW
    assert result["requires_user_authorization"] is True


def test_recommendation_engine_accepts_string_risk_level() -> None:
    result = RecommendationEngine().recommend("CRITICAL", PaymentCategory.UTILITY)

    assert result["recommendation"] == AllowedAction.SEND_NUDGE.value
    assert AllowedAction.RECOMMEND_HUMAN_ESCALATION.value in result["allowed_actions"]
    assert result["execution_boundary"] == ExecutionBoundary.USER_AUTHORIZATION_REQUIRED_IN_PARTNER_FLOW
