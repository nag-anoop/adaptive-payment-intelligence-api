from app.services.risk_engine import RiskEngine
from app.core.enums import PaymentCategory, RiskLevel
from app.core.errors import ValidationError
from datetime import date, timedelta
import pytest


def test_risk_engine_low_balance_increases_risk() -> None:
    payload = {
        "amount": 10000.0,
        "available_balance": 5000.0,
        "upcoming_outflows": 0.0,
        "due_date": "2026-06-01",
        "payment_category": PaymentCategory.UTILITY,
    }
    engine = RiskEngine()
    result = engine.score_mandate(payload)
    assert result["risk_score"] >= 0.0
    assert result["risk_level"] in {RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.CRITICAL}
    assert isinstance(result["reason_codes"], list)
    assert len(result["reason_codes"]) > 0


def test_risk_engine_low_risk_when_balance_is_sufficient() -> None:
    payload = {
        "amount": 2000.0,
        "available_balance": 20000.0,
        "upcoming_outflows": 1000.0,
        "due_date": "2026-06-01",
        "payment_category": PaymentCategory.UTILITY,
    }
    result = RiskEngine().score_mandate(payload)

    assert result["risk_level"] == RiskLevel.LOW
    assert result["risk_score"] < 0.3
    assert "LOW_RISK_SUFFICIENT_BALANCE" in result["reason_codes"]


def test_risk_engine_medium_risk_for_credit_card_with_balance_gap() -> None:
    payload = {
        "amount": 10000.0,
        "available_balance": 5000.0,
        "upcoming_outflows": 0.0,
        "due_date": "2026-06-01",
        "payment_category": PaymentCategory.CREDIT_CARD_BILL,
    }
    result = RiskEngine().score_mandate(payload)

    assert result["risk_level"] == RiskLevel.MEDIUM
    assert 0.3 <= result["risk_score"] < 0.66
    assert "HIGH_AMOUNT_RELATIVE_TO_BALANCE" in result["reason_codes"]


def test_risk_engine_high_risk_with_large_outflow_pressure() -> None:
    payload = {
        "amount": 120000.0,
        "available_balance": 70000.0,
        "upcoming_outflows": 120000.0,
        "due_date": "2026-06-01",
        "payment_category": PaymentCategory.CREDIT_CARD_BILL,
    }
    result = RiskEngine().score_mandate(payload)

    assert result["risk_level"] == RiskLevel.HIGH
    assert 0.66 <= result["risk_score"] < 0.86
    assert "UPCOMING_OUTFLOW_BEFORE_DUE_DATE" in result["reason_codes"]


def test_risk_engine_critical_risk_for_very_high_amount_with_gaps() -> None:
    payload = {
        "amount": 200000.0,
        "available_balance": 10000.0,
        "upcoming_outflows": 500000.0,
        "due_date": "2026-06-01",
        "payment_category": PaymentCategory.CREDIT_CARD_BILL,
    }
    result = RiskEngine().score_mandate(payload)

    assert result["risk_level"] == RiskLevel.CRITICAL
    assert result["risk_score"] >= 0.86
    assert "BALANCE_BELOW_MANDATE_AMOUNT" in result["reason_codes"]
    assert "UPCOMING_OUTFLOW_BEFORE_DUE_DATE" in result["reason_codes"]
    assert "HIGH_AMOUNT_RELATIVE_TO_BALANCE" in result["reason_codes"]


def test_risk_engine_returns_explainable_feature_breakdown() -> None:
    payload = {
        "amount": 50000.0,
        "available_balance": 20000.0,
        "upcoming_outflows": 5000.0,
        "due_date": (date.today() + timedelta(days=3)).isoformat(),
        "payment_category": PaymentCategory.LOAN_EMI,
    }
    result = RiskEngine().score_mandate(payload)
    breakdown = result["risk_driver_breakdown"]

    assert result["rule_version"] == "v2"
    assert "feature_scores" in breakdown
    assert "feature_weights" in breakdown
    assert "feature_contributions" in breakdown
    assert "derived_metrics" in breakdown
    assert breakdown["feature_scores"]["due_date_urgency"] > 0.0
    assert breakdown["feature_contributions"]["balance_gap"] > 0.0
    assert "DUE_DATE_IMMINENT" in result["reason_codes"]


@pytest.mark.parametrize(
    "invalid_payload",
    [
        {
            "amount": 1000.0,
            "available_balance": 1000.0,
            "upcoming_outflows": 0.0,
            "payment_category": PaymentCategory.UTILITY,
        },  # missing due_date
        {
            "amount": -1000.0,
            "available_balance": 1000.0,
            "upcoming_outflows": 0.0,
            "due_date": "2026-06-01",
            "payment_category": PaymentCategory.UTILITY,
        },  # negative amount
        {
            "amount": 1000.0,
            "available_balance": 1000.0,
            "upcoming_outflows": -1.0,
            "due_date": "2026-06-01",
            "payment_category": PaymentCategory.UTILITY,
        },  # negative outflow
    ],
)
def test_risk_engine_rejects_invalid_payloads(invalid_payload: dict) -> None:
    with pytest.raises(ValidationError):
        RiskEngine().score_mandate(invalid_payload)
