from datetime import date, datetime
from typing import Any, Dict, List
from app.core.enums import RiskLevel, PaymentCategory
from app.core.errors import ValidationError


class RiskEngine:
    RULE_VERSION = "v2"

    CATEGORY_PRIORS = {
        PaymentCategory.CREDIT_CARD_BILL: 0.65,
        PaymentCategory.LOAN_EMI: 0.55,
        PaymentCategory.RENT: 0.45,
        PaymentCategory.INSURANCE: 0.35,
        PaymentCategory.SIP: 0.35,
        PaymentCategory.MUTUAL_FUND: 0.35,
        PaymentCategory.EDUCATION_FEE: 0.30,
        PaymentCategory.UTILITY: 0.15,
        PaymentCategory.TELECOM: 0.15,
        PaymentCategory.OTT_SUBSCRIPTION: 0.10,
        PaymentCategory.OTHER: 0.25,
    }

    FEATURE_WEIGHTS = {
        "balance_gap": 0.28,
        "cash_buffer_shortfall": 0.22,
        "upcoming_outflow_pressure": 0.18,
        "due_date_urgency": 0.08,
        "amount_scale": 0.16,
        "category_prior": 0.18,
        "liquidity_stress_interaction": 0.12,
    }

    def score_mandate(self, payload: dict) -> dict:
        amount = payload.get("amount")
        available_balance = payload.get("available_balance")
        upcoming_outflows = payload.get("upcoming_outflows", 0.0)
        due_date = payload.get("due_date")
        payment_category = payload.get("payment_category")

        if amount is None or available_balance is None or payment_category is None or due_date is None:
            raise ValidationError("Missing mandate financial summary")

        if amount < 0 or available_balance < 0 or upcoming_outflows < 0:
            raise ValidationError("Negative numeric values are not allowed")

        payment_category = self._payment_category(payment_category)
        balance_gap = max(0.0, amount - available_balance)
        post_mandate_surplus = max(0.0, available_balance - amount)
        buffer_gap = max(0.0, upcoming_outflows - post_mandate_surplus)
        net_balance_after_outflows = available_balance - upcoming_outflows

        balance_gap_score = self._clamp(balance_gap / max(1.0, amount))
        cash_buffer_shortfall_score = self._clamp((1.0 - (net_balance_after_outflows / max(1.0, amount))) / 2.0)
        upcoming_outflow_score = self._clamp(buffer_gap / max(1.0, amount))
        due_date_urgency_score = self._due_date_urgency(due_date)
        amount_scale_score = self._amount_scale(amount)
        category_prior_score = self.CATEGORY_PRIORS.get(payment_category, self.CATEGORY_PRIORS[PaymentCategory.OTHER])
        liquidity_stress_interaction = (
            1.0 if balance_gap_score > 0.50 and upcoming_outflow_score > 0.50 else 0.0
        )

        feature_scores = {
            "balance_gap": balance_gap_score,
            "cash_buffer_shortfall": cash_buffer_shortfall_score,
            "upcoming_outflow_pressure": upcoming_outflow_score,
            "due_date_urgency": due_date_urgency_score,
            "amount_scale": amount_scale_score,
            "category_prior": category_prior_score,
            "liquidity_stress_interaction": liquidity_stress_interaction,
        }
        feature_contributions = {
            feature: round(value * self.FEATURE_WEIGHTS[feature], 4)
            for feature, value in feature_scores.items()
        }
        score = self._clamp(sum(feature_contributions.values()))
        reasons: List[str] = []
        breakdown: Dict[str, Any] = {
            "feature_scores": {feature: round(value, 4) for feature, value in feature_scores.items()},
            "feature_weights": self.FEATURE_WEIGHTS,
            "feature_contributions": feature_contributions,
            "derived_metrics": {
                "balance_gap": round(balance_gap, 2),
                "buffer_gap": round(buffer_gap, 2),
                "net_balance_after_outflows": round(net_balance_after_outflows, 2),
                "post_mandate_surplus": round(post_mandate_surplus, 2),
            },
            # Backward-compatible aliases used by older clients and examples.
            "balance_gap_score": round(balance_gap_score, 4),
            "upcoming_outflow_score": round(upcoming_outflow_score, 4),
            "amount_volatility_score": round(amount_scale_score, 4),
        }

        if balance_gap_score > 0.25:
            reasons.append("BALANCE_BELOW_MANDATE_AMOUNT")
        if upcoming_outflow_score > 0.5:
            reasons.append("UPCOMING_OUTFLOW_BEFORE_DUE_DATE")
        if amount / max(1.0, available_balance) > 0.8:
            reasons.append("HIGH_AMOUNT_RELATIVE_TO_BALANCE")
        if cash_buffer_shortfall_score > 0.5:
            reasons.append("LOW_POST_OUTFLOW_CASH_BUFFER")
        if due_date_urgency_score > 0.7:
            reasons.append("DUE_DATE_IMMINENT")
        if category_prior_score >= 0.55:
            reasons.append("HIGH_PRIORITY_PAYMENT_CATEGORY")
        if liquidity_stress_interaction > 0.0:
            reasons.append("COMBINED_BALANCE_AND_OUTFLOW_STRESS")

        if score < 0.3:
            level = RiskLevel.LOW
        elif score < 0.66:
            level = RiskLevel.MEDIUM
        elif score < 0.86:
            level = RiskLevel.HIGH
        else:
            level = RiskLevel.CRITICAL

        if not reasons:
            reasons.append("LOW_RISK_SUFFICIENT_BALANCE")

        return {
            "risk_score": round(score, 4),
            "risk_level": level,
            "reason_codes": reasons,
            "risk_driver_breakdown": breakdown,
            "rule_version": self.RULE_VERSION,
        }

    def _payment_category(self, value: PaymentCategory | str) -> PaymentCategory:
        if isinstance(value, PaymentCategory):
            return value
        try:
            return PaymentCategory(value)
        except ValueError as exc:
            raise ValidationError("Unsupported payment category") from exc

    def _due_date_urgency(self, due_date: date | datetime | str) -> float:
        parsed_due_date = self._parse_due_date(due_date)
        days_until_due = (parsed_due_date - date.today()).days
        if days_until_due <= 0:
            return 1.0
        if days_until_due >= 30:
            return 0.0
        return self._clamp((30 - days_until_due) / 30)

    def _parse_due_date(self, due_date: date | datetime | str) -> date:
        if isinstance(due_date, datetime):
            return due_date.date()
        if isinstance(due_date, date):
            return due_date
        if isinstance(due_date, str):
            try:
                return datetime.fromisoformat(due_date).date()
            except ValueError as exc:
                raise ValidationError("Invalid due_date format") from exc
        raise ValidationError("Invalid due_date format")

    def _amount_scale(self, amount: float) -> float:
        if amount <= 0:
            return 0.0
        if amount >= 200000:
            return 1.0
        return self._clamp(amount / 200000)

    def _clamp(self, value: float) -> float:
        return min(1.0, max(0.0, value))
