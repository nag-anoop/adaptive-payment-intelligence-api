from datetime import datetime, timedelta, timezone

from app.core.enums import RiskLevel


class RetryOptimizer:
    def recommend(self, risk_level: RiskLevel | str, amount: float, metadata: dict | None = None) -> dict:
        if isinstance(risk_level, str):
            risk_level = RiskLevel(risk_level)
        now = datetime.now(timezone.utc).replace(microsecond=0)
        delay_hours = {
            RiskLevel.LOW: 1,
            RiskLevel.MEDIUM: 6,
            RiskLevel.HIGH: 24,
            RiskLevel.CRITICAL: 48,
        }[risk_level]
        window_start = now + timedelta(hours=delay_hours)
        window_end = window_start + timedelta(hours=2)
        return {
            "recommended_action": "RECOMMEND_RETRY_WINDOW",
            "retry_after": window_start.isoformat(),
            "retry_before": window_end.isoformat(),
            "reason_codes": [f"{risk_level.value}_RISK_RETRY_DELAY", "NON_EXECUTION_RECOMMENDATION"],
            "expected_recovery_uplift": round(max(0.02, min(0.18, amount / 1_000_000)), 4),
            "execution_boundary": "RECOMMENDATION_ONLY",
            "requires_user_authorization": False,
            "metadata": metadata or {},
        }
