from datetime import datetime, timezone, date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings
from app.core.errors import ComplianceViolationError, RateLimitExceededError
from app.core.security import compute_api_key_hash
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.api_credential import ApiCredential
from app.models.consent_context import ConsentContext
from app.models.partner_tenant import PartnerTenant
from app.core.enums import Audience, Channel
from app.models.risk_decision import RiskDecision
from app.repositories.audit_repository import AuditRepository
from app.services.copilot_orchestrator import CopilotOrchestrator
from app.services.embedding_service import EmbeddingService
from app.services.explainability_service import ExplainabilityService
from app.services.handoff_service import HandoffService
from app.services.nudge_service import NudgeGenerator
from app.services.policy_rag_service import PolicyRagService
from app.services.rate_limit_service import RateLimitService
from app.services.retry_optimizer import RetryOptimizer


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite+pysqlite://",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    import app.models.api_credential
    import app.models.audit_event
    import app.models.balance_snapshot
    import app.models.consent_context
    import app.models.idempotency_record
    import app.models.intelligence
    import app.models.obligation
    import app.models.partner_handoff
    import app.models.partner_tenant
    import app.models.policy
    import app.models.risk_decision

    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    with SessionLocal() as session:
        tenant = PartnerTenant(
            partner_id="BANK_001",
            name="Demo Bank",
            partner_type="BANK",
            status="ACTIVE",
            policy='{"allowed_actions":["NO_ACTION","SEND_NUDGE","RECOMMEND_ADD_FUNDS"],"version":"test"}',
        )
        credential = ApiCredential(
            partner_id="BANK_001",
            api_key_hash=compute_api_key_hash("demo-api-key-1234", settings.api_key_salt.get_secret_value()),
            status="ACTIVE",
            scopes=["*"],
            rate_limit_per_minute=1000,
        )
        consent = ConsentContext(
            partner_id="BANK_001",
            user_ref="USER_001",
            consent_id="CONSENT_001",
            status="ACTIVE",
            scope="RECURRING_PAYMENT",
        )
        session.add_all([tenant, credential, consent])
        session.commit()
        yield session


@pytest.fixture
def integration_client(monkeypatch: pytest.MonkeyPatch, db_session) -> TestClient:
    monkeypatch.setattr("app.main.init_db", lambda: None)
    monkeypatch.setattr(RateLimitService, "allow", lambda self, partner_id, limit_per_minute: None)

    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def auth_headers(key: str = "risk-key") -> dict[str, str]:
    return {
        "X-Partner-Id": "BANK_001",
        "X-API-Key": "demo-api-key-1234",
        "X-Idempotency-Key": key,
    }


def risk_payload(decision_id: str = "DECISION_001", amount: float = 2500) -> dict:
    return {
        "decision_id": decision_id,
        "mandate_ref": "MANDATE_001",
        "user_ref": "USER_001",
        "amount": amount,
        "currency": "INR",
        "due_date": (date.today() + timedelta(days=5)).isoformat(),
        "payment_category": "UTILITY",
        "available_balance": 10000,
        "upcoming_outflows": 1000,
        "consent_id": "CONSENT_001",
        "consent_status": "ACTIVE",
    }


def risk_payload_without_balance(decision_id: str = "DECISION_SNAPSHOT", amount: float = 2500) -> dict:
    payload = risk_payload(decision_id, amount)
    payload.pop("available_balance")
    payload.pop("upcoming_outflows")
    return payload


def test_idempotency_replay_and_conflict(integration_client: TestClient) -> None:
    first = integration_client.post("/api/v1/mandates/risk", json=risk_payload(), headers=auth_headers("idem-1"))
    second = integration_client.post("/api/v1/mandates/risk", json=risk_payload(), headers=auth_headers("idem-1"))
    conflict = integration_client.post(
        "/api/v1/mandates/risk",
        json=risk_payload(decision_id="DECISION_002", amount=3000),
        headers=auth_headers("idem-1"),
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["audit_id"] == first.json()["audit_id"]
    assert conflict.status_code == 409
    assert conflict.json()["code"] == "IDEMPOTENCY_CONFLICT"


def test_balance_snapshot_ingestion_and_risk_snapshot_fallback(integration_client: TestClient) -> None:
    snapshot_payload = {
        "user_ref": "USER_001",
        "consent_id": "CONSENT_001",
        "available_balance": 6000,
        "upcoming_outflows": 1500,
        "currency": "INR",
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "freshness_seconds": 3600,
        "metadata": {"source_system": "partner-core"},
    }

    first = integration_client.post(
        "/api/v1/balances/snapshots",
        json=snapshot_payload,
        headers=auth_headers("balance-1"),
    )
    replay = integration_client.post(
        "/api/v1/balances/snapshots",
        json=snapshot_payload,
        headers=auth_headers("balance-1"),
    )
    risk = integration_client.post(
        "/api/v1/mandates/risk",
        json=risk_payload_without_balance("DECISION_FROM_SNAPSHOT"),
        headers=auth_headers("risk-from-snapshot"),
    )

    assert first.status_code == 200
    assert replay.status_code == 200
    assert replay.json()["snapshot_id"] == first.json()["snapshot_id"]
    assert risk.status_code == 200
    assert risk.json()["risk_driver_breakdown"]["derived_metrics"]["post_mandate_surplus"] == 3500


def test_risk_without_balance_or_snapshot_is_rejected(integration_client: TestClient) -> None:
    response = integration_client.post(
        "/api/v1/mandates/risk",
        json={**risk_payload_without_balance("DECISION_NO_SNAPSHOT"), "user_ref": "USER_NO_BALANCE"},
        headers=auth_headers("missing-balance"),
    )

    assert response.status_code == 422
    assert "Balance summary required" in response.json()["error"]


def test_scope_authorization_blocks_missing_scope(integration_client: TestClient, db_session) -> None:
    credential = db_session.query(ApiCredential).filter(ApiCredential.partner_id == "BANK_001").one()
    credential.scopes = ["audit:read"]
    db_session.commit()

    response = integration_client.post(
        "/api/v1/mandates/risk",
        json=risk_payload("DECISION_SCOPE"),
        headers=auth_headers("scope-key"),
    )

    assert response.status_code == 403
    assert response.json()["code"] == "AUTHORIZATION_ERROR"


def test_invalid_api_key_is_rejected(integration_client: TestClient) -> None:
    response = integration_client.post(
        "/api/v1/mandates/risk",
        json=risk_payload("DECISION_BAD_KEY"),
        headers={**auth_headers("bad-key"), "X-API-Key": "wrong-api-key"},
    )

    assert response.status_code == 401
    assert response.json()["code"] == "AUTHENTICATION_ERROR"


def test_mutating_route_requires_idempotency_key(integration_client: TestClient) -> None:
    headers = {
        "X-Partner-Id": "BANK_001",
        "X-API-Key": "demo-api-key-1234",
    }

    response = integration_client.post(
        "/api/v1/mandates/risk",
        json=risk_payload("DECISION_MISSING_IDEMPOTENCY"),
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["code"] == "MISSING_IDEMPOTENCY_KEY"


def test_new_intelligence_endpoints(integration_client: TestClient, db_session) -> None:
    risk = integration_client.post(
        "/api/v1/mandates/risk",
        json=risk_payload("DECISION_INTEL"),
        headers=auth_headers("intel-risk"),
    )
    assert risk.status_code == 200

    retry = integration_client.post(
        "/api/v1/retries/optimize",
        json={"decision_id": "DECISION_INTEL", "risk_level": "MEDIUM", "amount": 2500},
        headers=auth_headers("retry-key"),
    )
    nudge = integration_client.post(
        "/api/v1/nudges/generate",
        json={"decision_id": "DECISION_INTEL", "risk_level": "MEDIUM", "audience": "END_USER", "channel": "IN_APP"},
        headers=auth_headers("nudge-key"),
    )
    explanation = integration_client.post(
        "/api/v1/explanations",
        json={"decision_id": "DECISION_INTEL", "audience": "COMPLIANCE"},
        headers=auth_headers("explain-key"),
    )

    assert retry.status_code == 200
    assert retry.json()["recommended_action"] == "RECOMMEND_RETRY_WINDOW"
    assert nudge.status_code == 200
    assert "provider app" in nudge.json()["message"]
    assert explanation.status_code == 200
    assert "Rule" in explanation.json()["explanation"]


def test_batch_metrics_and_copilot_disabled(integration_client: TestClient) -> None:
    batch = integration_client.post(
        "/api/v1/mandates/batch-risk",
        json={"mandates": [risk_payload("DECISION_BATCH")]},
        headers=auth_headers("batch-key"),
    )
    metrics = integration_client.get(
        "/api/v1/metrics",
        headers={"X-Partner-Id": "BANK_001", "X-API-Key": "demo-api-key-1234"},
    )
    copilot = integration_client.post(
        "/api/v1/copilot/query",
        json={"query": "summarize recent decisions"},
        headers=auth_headers("copilot-key"),
    )

    assert batch.status_code == 200
    assert batch.json()["count"] == 1
    assert metrics.status_code == 200
    assert "apix_" in metrics.text
    assert copilot.status_code == 422
    assert copilot.json()["error"] == "Copilot is disabled"


def test_handoff_rolls_back_when_audit_fails(monkeypatch: pytest.MonkeyPatch, db_session) -> None:
    def _fail_create(self, event):
        raise RuntimeError("audit failure")

    monkeypatch.setattr(AuditRepository, "create", _fail_create)

    with pytest.raises(RuntimeError):
        HandoffService(db_session).create_handoff("BANK_001", "DECISION_FAIL", {"action": "SEND_NUDGE"}, "trace")

    from app.models.partner_handoff import PartnerHandoff

    assert db_session.query(PartnerHandoff).filter(PartnerHandoff.decision_id == "DECISION_FAIL").count() == 0


def test_local_ai_services_and_guardrails(db_session) -> None:
    embeddings = EmbeddingService()
    left = embeddings.embed("payment failure retry policy")
    right = embeddings.embed("retry payment policy")
    assert embeddings.similarity(left, right) > 0

    rag = PolicyRagService(db_session)
    rag.ingest_document("BANK_001", "Policy", "local", "Payment execution is blocked. Retry recommendations are allowed.")
    assert rag.search("BANK_001", "retry policy", 1)[0]["score"] > 0

    decision = RiskDecision(
        partner_id="BANK_001",
        decision_id="DECISION_EXPLAIN",
        mandate_ref="MANDATE_X",
        user_ref="USER_001",
        risk_score=0.7,
        risk_level="HIGH",
        reason_codes=["BALANCE_BELOW_MANDATE_AMOUNT"],
        recommendation="SEND_NUDGE",
        execution_boundary="RECOMMENDATION_ONLY",
        audit_id="AUDIT_X",
        trace_id="TRACE_X",
        risk_driver_breakdown={},
        rule_version="v2",
        requires_user_authorization=False,
    )
    assert "high risk" in ExplainabilityService().explain(decision, audience=Audience.END_USER)["explanation"]
    assert RetryOptimizer().recommend("LOW", 1000)["recommended_action"] == "RECOMMEND_RETRY_WINDOW"
    assert "message" in NudgeGenerator().generate(
        "DECISION_EXPLAIN",
        "LOW",
        audience=Audience.END_USER,
        channel=Channel.IN_APP,
    )

    with pytest.raises(ComplianceViolationError):
        CopilotOrchestrator(db_session).answer("BANK_001", "execute payment now")


def test_rate_limit_blocks_after_threshold(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(RateLimitService, "_allow_redis", lambda self, partner_id, limit_per_minute: False)
    service = RateLimitService()
    service._events.clear()
    service.allow("PARTNER_RATE", 1)
    with pytest.raises(RateLimitExceededError):
        service.allow("PARTNER_RATE", 1)


def test_rate_limit_uses_redis_counter(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeRedis:
        def __init__(self) -> None:
            self.values: dict[str, int] = {}
            self.expirations: dict[str, int] = {}

        def incr(self, key: str) -> int:
            self.values[key] = self.values.get(key, 0) + 1
            return self.values[key]

        def expire(self, key: str, seconds: int) -> None:
            self.expirations[key] = seconds

    fake = FakeRedis()
    monkeypatch.setattr(RateLimitService, "_redis", fake)
    service = RateLimitService()

    service.allow("PARTNER_REDIS", 1)
    with pytest.raises(RateLimitExceededError):
        service.allow("PARTNER_REDIS", 1)

    assert list(fake.expirations.values()) == [70]


def test_obligation_risk_outcomes_nudge_events_and_analytics(integration_client: TestClient) -> None:
    risk = integration_client.post(
        "/api/v1/obligations/risk",
        json={
            "decision_id": "DECISION_OBLIGATION_001",
            "obligation_id": "OBLIGATION_001",
            "obligation_type": "INSURANCE_PREMIUM",
            "user_ref": "USER_001",
            "amount": 9000,
            "currency": "INR",
            "due_date": (date.today() + timedelta(days=2)).isoformat(),
            "payment_category": "INSURANCE",
            "mandate_status": "ACTIVE",
            "available_balance": 3000,
            "upcoming_outflows": 1000,
            "historical_features": {"attempt_count": 4, "failure_count": 1},
            "consent_id": "CONSENT_001",
            "consent_status": "ACTIVE",
        },
        headers=auth_headers("obligation-risk"),
    )
    nudge_event = integration_client.post(
        "/api/v1/nudges/events",
        json={
            "event_id": "NUDGE_EVENT_001",
            "nudge_id": "NUDGE_001",
            "decision_id": "DECISION_OBLIGATION_001",
            "obligation_id": "OBLIGATION_001",
            "event_type": "SENT",
            "channel": "IN_APP",
            "occurred_at": datetime.now(timezone.utc).isoformat(),
        },
        headers=auth_headers("nudge-event"),
    )
    attempt = integration_client.post(
        "/api/v1/outcomes/attempts",
        json={
            "attempt_id": "ATTEMPT_001",
            "obligation_id": "OBLIGATION_001",
            "decision_id": "DECISION_OBLIGATION_001",
            "attempted_at": datetime.now(timezone.utc).isoformat(),
            "amount": 9000,
            "currency": "INR",
            "status": "SUCCEEDED",
        },
        headers=auth_headers("attempt-event"),
    )
    uplift = integration_client.get(
        "/api/v1/analytics/recovery-uplift",
        headers={"X-Partner-Id": "BANK_001", "X-API-Key": "demo-api-key-1234"},
    )
    reason_performance = integration_client.get(
        "/api/v1/analytics/reason-code-performance",
        headers={"X-Partner-Id": "BANK_001", "X-API-Key": "demo-api-key-1234"},
    )

    assert risk.status_code == 200
    assert risk.json()["obligation_type"] == "INSURANCE_PREMIUM"
    assert risk.json()["confidence_score"] >= 0.7
    assert "BALANCE_BELOW_MANDATE_AMOUNT" in risk.json()["reason_codes"]
    assert nudge_event.status_code == 200
    assert attempt.status_code == 200
    assert uplift.status_code == 200
    assert uplift.json()["nudged_attempts"] == 1
    assert uplift.json()["nudged_success_rate"] == 1.0
    assert reason_performance.status_code == 200
    assert reason_performance.json()["reason_codes"]


def test_database_uniqueness_is_tenant_scoped_and_idempotency_is_unique(db_session) -> None:
    from app.models.idempotency_record import IdempotencyRecord

    db_session.add(
        PartnerTenant(
            partner_id="BANK_002",
            name="Second Bank",
            partner_type="BANK",
            status="ACTIVE",
        )
    )
    db_session.commit()

    decision_payload = {
        "decision_id": "SHARED_DECISION",
        "mandate_ref": "MANDATE_SHARED",
        "user_ref": "USER_SHARED",
        "risk_score": 0.2,
        "confidence_score": 0.8,
        "risk_level": "LOW",
        "reason_codes": ["LOW_RISK_SUFFICIENT_BALANCE"],
        "recommendation": "NO_ACTION",
        "execution_boundary": "RECOMMENDATION_ONLY",
        "audit_id": "AUDIT_SHARED",
        "trace_id": "TRACE_SHARED",
        "rule_version": "v1",
        "policy_version": "default",
        "requires_user_authorization": False,
    }
    db_session.add(RiskDecision(partner_id="BANK_001", **decision_payload))
    db_session.add(RiskDecision(partner_id="BANK_002", **{**decision_payload, "audit_id": "AUDIT_SHARED_2"}))
    db_session.commit()

    db_session.add(
        RiskDecision(
            partner_id="BANK_001",
            **{**decision_payload, "audit_id": "AUDIT_SHARED_3", "trace_id": "TRACE_SHARED_3"},
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    db_session.add(
        IdempotencyRecord(
            partner_id="BANK_001",
            endpoint="/mandates/risk",
            idempotency_key="idem-db",
            request_hash="hash-1",
            response_body={"ok": True},
        )
    )
    db_session.add(
        IdempotencyRecord(
            partner_id="BANK_001",
            endpoint="/mandates/risk",
            idempotency_key="idem-db",
            request_hash="hash-1",
            response_body={"ok": True},
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
