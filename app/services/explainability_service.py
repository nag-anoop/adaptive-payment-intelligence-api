from app.core.enums import Audience


class ExplainabilityService:
    def explain(self, decision: object, audience: Audience) -> dict:
        risk_score = float(getattr(decision, "risk_score"))
        risk_level = str(getattr(decision, "risk_level"))
        reasons = list(getattr(decision, "reason_codes") or [])
        base = {
            "decision_id": str(getattr(decision, "decision_id")),
            "risk_score": risk_score,
            "risk_level": risk_level,
            "reason_codes": reasons,
            "execution_boundary": str(getattr(decision, "execution_boundary")),
            "requires_user_authorization": bool(getattr(decision, "requires_user_authorization", False)),
        }
        if audience == Audience.END_USER:
            text = f"This payment is {risk_level.lower()} risk because: {', '.join(reasons)}."
        elif audience == Audience.COMPLIANCE:
            text = (
                f"Rule {getattr(decision, 'rule_version', 'unknown')} produced score {risk_score:.4f}. "
                f"Policy {getattr(decision, 'policy_version', 'default')} applies."
            )
        else:
            text = f"Operational risk summary: {risk_level} risk, score {risk_score:.2f}, reasons {', '.join(reasons)}."
        return {**base, "audience": audience.value, "explanation": text}
