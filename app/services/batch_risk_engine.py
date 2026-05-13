from app.services.risk_engine import RiskEngine


class BatchRiskEngine:
    def __init__(self) -> None:
        self.risk_engine = RiskEngine()

    def score(self, mandates: list[dict]) -> dict:
        decisions = []
        value_at_risk = 0.0
        for mandate in mandates:
            result = self.risk_engine.score_mandate(mandate)
            amount = float(mandate.get("amount", 0.0))
            if result["risk_level"].value in {"HIGH", "CRITICAL"}:
                value_at_risk += amount
            decisions.append({**mandate, **result})
        return {
            "count": len(decisions),
            "high_risk_count": sum(1 for item in decisions if item["risk_level"].value in {"HIGH", "CRITICAL"}),
            "value_at_risk": round(value_at_risk, 2),
            "decisions": decisions,
        }
