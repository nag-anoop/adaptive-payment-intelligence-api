import uuid

from app.core.enums import Audience, Channel, RiskLevel
from app.core.guardrails import validate_recommendation_actions
from app.core.enums import AllowedAction


class NudgePolicyService:
    def validate(self, message: str) -> None:
        blocked_terms = ["pay now automatically", "debit will be executed", "share upi pin", "share pin"]
        if any(term in message.lower() for term in blocked_terms):
            from app.core.errors import ComplianceViolationError

            raise ComplianceViolationError("Unsafe nudge text")


class NudgeGenerator:
    def generate(
        self,
        decision_id: str,
        risk_level: RiskLevel | str,
        audience: Audience,
        channel: Channel,
        amount: float | None = None,
        partner_name: str | None = None,
    ) -> dict:
        validate_recommendation_actions([AllowedAction.SEND_NUDGE])
        if isinstance(risk_level, str):
            risk_level = RiskLevel(risk_level)
        amount_text = f" of INR {amount:.2f}" if amount is not None else ""
        partner_text = f" for {partner_name}" if partner_name else ""
        if audience == Audience.END_USER:
            message = (
                f"Your upcoming recurring payment{amount_text}{partner_text} has {risk_level.value.lower()} failure risk. "
                "Please review balance or mandate details in your provider app before the due date."
            )
        elif audience == Audience.BANK_OPS:
            message = (
                f"Decision {decision_id} is {risk_level.value.lower()} risk. "
                "Send an informational reminder or route the user to the partner authorization flow."
            )
        else:
            message = (
                f"Decision {decision_id} nudge generated as recommendation-only evidence with no payment execution."
            )
        NudgePolicyService().validate(message)
        return {
            "nudge_id": str(uuid.uuid4()),
            "decision_id": decision_id,
            "audience": audience.value,
            "channel": channel.value,
            "message": message,
            "execution_boundary": "RECOMMENDATION_ONLY",
            "requires_user_authorization": False,
        }
