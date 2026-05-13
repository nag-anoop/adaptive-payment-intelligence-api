from app.core.enums import AllowedAction, ExecutionBoundary, RiskLevel, PaymentCategory
from app.core.guardrails import validate_recommendation_actions


class RecommendationEngine:
    def recommend(self, risk_level: RiskLevel | str, payment_category: PaymentCategory) -> dict:
        if isinstance(risk_level, str):
            risk_level = RiskLevel(risk_level)
        allowed_actions = [AllowedAction.NO_ACTION]
        execution_boundary = ExecutionBoundary.RECOMMENDATION_ONLY

        if risk_level == RiskLevel.LOW:
            allowed_actions = [AllowedAction.NO_ACTION, AllowedAction.SEND_INFORMATIONAL_CONFIRMATION]
        elif risk_level == RiskLevel.MEDIUM:
            allowed_actions = [AllowedAction.SEND_NUDGE, AllowedAction.RECOMMEND_ADD_FUNDS]
            execution_boundary = ExecutionBoundary.RECOMMENDATION_ONLY
        elif risk_level == RiskLevel.HIGH:
            allowed_actions = [
                AllowedAction.SEND_NUDGE,
                AllowedAction.RECOMMEND_ADD_FUNDS,
                AllowedAction.RECOMMEND_RETRY_AFTER_WINDOW,
                AllowedAction.RECOMMEND_MANDATE_UPDATE_THROUGH_PARTNER_FLOW,
            ]
            execution_boundary = ExecutionBoundary.USER_AUTHORIZATION_REQUIRED_IN_PARTNER_FLOW
        else:
            allowed_actions = [
                AllowedAction.SEND_NUDGE,
                AllowedAction.RECOMMEND_HUMAN_ESCALATION,
                AllowedAction.RECOMMEND_MANDATE_UPDATE_THROUGH_PARTNER_FLOW,
            ]
            execution_boundary = ExecutionBoundary.USER_AUTHORIZATION_REQUIRED_IN_PARTNER_FLOW

        validate_recommendation_actions(allowed_actions)
        return {
            "recommendation": allowed_actions[0].value,
            "allowed_actions": [action.value for action in allowed_actions],
            "execution_boundary": execution_boundary,
            "requires_user_authorization": execution_boundary != ExecutionBoundary.NO_ACTION,
        }
