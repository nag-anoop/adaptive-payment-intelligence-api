from datetime import datetime
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when

from app.core.enums import ExecutionBoundary, RiskLevel
from app.core.errors import ConsentValidationError
from app.core.security import PartnerContext, get_authenticated_partner, get_partner_context
from app.db.session import get_db
from app.main import app
from app.services.metrics_service import MetricsService


scenarios("features/api_functional.feature")

IDEMPOTENCY_HEADERS = {"X-Idempotency-Key": "test-idempotency-key"}


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    # Prevent startup DB initialization from requiring external services.
    monkeypatch.setattr("app.main.init_db", lambda: None)

    def _override_db():
        yield object()

    def _override_partner() -> str:
        return "BANK_001"

    def _override_context() -> PartnerContext:
        return PartnerContext(partner_id="BANK_001", scopes=["*"], rate_limit_per_minute=10000)

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_authenticated_partner] = _override_partner
    app.dependency_overrides[get_partner_context] = _override_context
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def state() -> dict:
    return {}


@given("consent validation passes")
def given_consent_validation_passes(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import mandates as mandates_module

    monkeypatch.setattr(mandates_module.ConsentValidator, "validate", lambda self, partner_id, consent_id: None)


@given("risk and recommendation engines return deterministic outputs")
def given_engines_return_deterministic_outputs(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import mandates as mandates_module

    monkeypatch.setattr(
        mandates_module.RiskEngine,
        "score_mandate",
        lambda self, payload: {
            "risk_score": 0.12,
            "risk_level": RiskLevel.LOW,
            "reason_codes": ["LOW_RISK_SUFFICIENT_BALANCE"],
            "risk_driver_breakdown": {"balance_gap_score": 0.0},
            "rule_version": "v1",
        },
    )
    monkeypatch.setattr(
        mandates_module.RecommendationEngine,
        "recommend",
        lambda self, risk_level, payment_category: {
            "recommendation": "NO_ACTION",
            "allowed_actions": ["NO_ACTION", "SEND_INFORMATIONAL_CONFIRMATION"],
            "execution_boundary": ExecutionBoundary.RECOMMENDATION_ONLY,
            "requires_user_authorization": True,
        },
    )


@given("audit and risk repositories accept persistence")
def given_repositories_accept_persistence(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import mandates as mandates_module

    monkeypatch.setattr(
        mandates_module.AuditService,
        "create_event",
        lambda self, partner_id, decision_id, event_type, payload, **kwargs: SimpleNamespace(audit_id="AUDIT_123"),
    )
    monkeypatch.setattr(mandates_module.RiskDecisionRepository, "create", lambda self, decision: decision)


@given("consent validation fails with missing consent")
def given_consent_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import mandates as mandates_module

    def _raise_consent_error(self, partner_id: str, consent_id: str) -> None:
        raise ConsentValidationError("Consent context not found")

    monkeypatch.setattr(mandates_module.ConsentValidator, "validate", _raise_consent_error)


@given("no risk decision exists for recommendation lookup")
def given_no_recommendation_decision(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import recommendations as recommendations_module

    monkeypatch.setattr(
        recommendations_module.RiskDecisionRepository,
        "get_by_decision_id",
        lambda self, decision_id, partner_id: None,
    )


@given("audit repository has decision events")
def given_audit_events(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import audit as audit_module

    fake_events = [
        SimpleNamespace(
            audit_id="AUDIT_1",
            decision_id="DECISION_FUNC_005",
            event_type="RISK_DECISION_CREATED",
            event_payload={"risk_level": "LOW"},
            created_at=datetime(2026, 5, 1, 18, 35, 11),
        ),
        SimpleNamespace(
            audit_id="AUDIT_2",
            decision_id="DECISION_FUNC_005",
            event_type="PARTNER_HANDOFF_CREATED",
            event_payload={"handoff_id": "HANDOFF_1"},
            created_at=datetime(2026, 5, 1, 18, 36, 0),
        ),
    ]
    monkeypatch.setattr(
        audit_module.AuditRepository,
        "get_decision_audit",
        lambda self, decision_id, partner_id: fake_events,
    )


@given("handoff service returns a pending handoff")
def given_handoff_service(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import handoffs as handoffs_module

    monkeypatch.setattr(
        handoffs_module.HandoffService,
        "create_handoff",
        lambda self, partner_id, decision_id, handoff_payload, trace_id, **kwargs: SimpleNamespace(
            handoff_id="HANDOFF_FUNC_001",
            decision_id=decision_id,
            status="PENDING",
        ),
    )


@given("tenant service can create and fetch a tenant")
def given_tenant_service(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import tenants as tenants_module

    monkeypatch.setattr(
        tenants_module.TenantService,
        "create_tenant",
        lambda self, partner_id, name, partner_type, branding, policy, api_key, **kwargs: SimpleNamespace(
            partner_id=partner_id,
            name=name,
            partner_type=partner_type,
            status="ACTIVE",
            branding='{"brand_name":"Demo Bank"}',
            policy='{"allowed_actions":["NO_ACTION"]}',
        ),
    )
    monkeypatch.setattr(
        tenants_module.TenantService,
        "get_tenant",
        lambda self, partner_id: SimpleNamespace(
            partner_id=partner_id,
            name="Demo Bank",
            partner_type="BANK",
            status="ACTIVE",
            branding='{"brand_name":"Demo Bank"}',
            policy='{"allowed_actions":["NO_ACTION"]}',
        ),
    )


@when("I request the API health endpoint")
def when_request_health(client: TestClient, state: dict) -> None:
    state["response"] = client.get("/api/v1/health")


@when("I submit a valid mandate risk request")
def when_submit_mandate_risk(client: TestClient, state: dict) -> None:
    state["response"] = client.post(
        "/api/v1/mandates/risk",
        json={
            "decision_id": "DECISION_FUNC_001",
            "mandate_ref": "MANDATE_FUNC_001",
            "user_ref": "USER_FUNC_001",
            "amount": 2500,
            "currency": "INR",
            "due_date": "2026-05-05",
            "payment_category": "UTILITY",
            "available_balance": 15000,
            "upcoming_outflows": 2000,
            "consent_id": "CONSENT_DEMO_001",
            "consent_status": "ACTIVE",
            "metadata": {"source": "functional-test"},
        },
        headers=IDEMPOTENCY_HEADERS,
    )


@when("I request recommendation for a missing decision")
def when_request_missing_recommendation(client: TestClient, state: dict) -> None:
    state["response"] = client.post(
        "/api/v1/recommendations/payment-action",
        json={
            "decision_id": "DECISION_UNKNOWN",
            "payment_category": "UTILITY",
            "amount": 3000,
            "currency": "INR",
            "mandate_ref": "MANDATE_003",
            "user_ref": "USER_003",
        },
        headers=IDEMPOTENCY_HEADERS,
    )


@when(parsers.parse('I request audit trail for decision "{decision_id}"'))
def when_request_audit(client: TestClient, state: dict, decision_id: str) -> None:
    state["response"] = client.get(f"/api/v1/audit/decisions/{decision_id}")


@when("I create a handoff request")
def when_create_handoff(client: TestClient, state: dict) -> None:
    state["response"] = client.post(
        "/api/v1/handoffs",
        json={"decision_id": "DECISION_FUNC_006", "handoff_payload": {"recommended_action": "SEND_NUDGE"}},
        headers=IDEMPOTENCY_HEADERS,
    )


@when(parsers.parse('I create tenant "{partner_id}" and fetch it'))
def when_create_and_fetch_tenant(client: TestClient, state: dict, partner_id: str) -> None:
    state["create_response"] = client.post(
        "/api/v1/tenants",
        json={
            "partner_id": partner_id,
            "name": "Demo Bank",
            "partner_type": "BANK",
            "branding": {"brand_name": "Demo Bank"},
            "policy": {"allowed_actions": ["NO_ACTION"]},
            "api_key": "demo-api-key",
        },
        headers=IDEMPOTENCY_HEADERS,
    )
    state["fetch_response"] = client.get(f"/api/v1/tenants/{partner_id}")


@then(parsers.parse("the response status code should be {status_code:d}"))
def then_response_status_code(state: dict, status_code: int) -> None:
    assert state["response"].status_code == status_code


@then("the health payload should report ok")
def then_health_payload_ok(state: dict) -> None:
    body = state["response"].json()
    assert body["status"] == "ok"
    assert body["version"] == "0.1.0"


@then("the mandate risk response should include decision details")
def then_mandate_response_has_details(state: dict) -> None:
    response = state["response"]
    body = response.json()
    assert body["decision_id"] == "DECISION_FUNC_001"
    assert body["risk_level"] == "LOW"
    assert body["recommendation"] == "NO_ACTION"
    assert body["audit_id"] == "AUDIT_123"
    assert response.headers["x-trace-id"] == body["trace_id"]


@then(parsers.parse('the error code should be "{error_code}"'))
def then_error_code_matches(state: dict, error_code: str) -> None:
    assert state["response"].json()["code"] == error_code


@then(parsers.parse("the audit response should include {event_count:d} events"))
def then_audit_event_count_matches(state: dict, event_count: int) -> None:
    body = state["response"].json()
    assert len(body["audit_trail"]) == event_count


@then(parsers.parse('the handoff response should include id "{handoff_id}"'))
def then_handoff_id_matches(state: dict, handoff_id: str) -> None:
    body = state["response"].json()
    assert body["handoff_id"] == handoff_id
    assert body["status"] == "PENDING"


@then(parsers.parse("the create tenant response status should be {status_code:d}"))
def then_create_tenant_status(state: dict, status_code: int) -> None:
    assert state["create_response"].status_code == status_code


@then(parsers.parse("the fetch tenant response status should be {status_code:d}"))
def then_fetch_tenant_status(state: dict, status_code: int) -> None:
    assert state["fetch_response"].status_code == status_code


@then(parsers.parse('both tenant responses should include partner id "{partner_id}"'))
def then_tenant_partner_ids(state: dict, partner_id: str) -> None:
    assert state["create_response"].json()["partner_id"] == partner_id
    assert state["fetch_response"].json()["partner_id"] == partner_id
from datetime import datetime
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.core.enums import ExecutionBoundary, RiskLevel
from app.core.errors import ConsentValidationError
from app.core.security import PartnerContext, get_authenticated_partner, get_partner_context
from app.db.session import get_db
from app.main import app


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    # Prevent startup from touching a real postgres instance during tests.
    monkeypatch.setattr("app.main.init_db", lambda: None)

    def _override_db():
        yield object()

    def _override_partner() -> str:
        return "BANK_001"

    def _override_context() -> PartnerContext:
        return PartnerContext(partner_id="BANK_001", scopes=["*"], rate_limit_per_minute=10000)

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_authenticated_partner] = _override_partner
    app.dependency_overrides[get_partner_context] = _override_context
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_health_endpoint_returns_ok(client: TestClient) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"] == "0.1.0"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["cross-origin-resource-policy"] == "same-origin"
    assert response.headers["cache-control"] == "no-store"


def test_internal_metrics_requires_scrape_token(client: TestClient) -> None:
    response = client.get("/internal/metrics")

    assert response.status_code == 401
    assert response.json()["code"] == "AUTHENTICATION_ERROR"


def test_internal_metrics_returns_prometheus_payload(client: TestClient) -> None:
    MetricsService.increment("test_counter_total", {"label": "value"})
    MetricsService.observe("request_duration_seconds", 0.02, {"method": "GET", "path": "/unit", "status": "200"})

    response = client.get("/internal/metrics", headers={"Authorization": "Bearer apix-local-metrics-token"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert 'apix_test_counter_total{label="value"}' in response.text
    assert 'apix_request_duration_seconds_bucket{le="0.025",method="GET",path="/unit",status="200"}' in response.text


def test_mandates_risk_happy_path_returns_decision_payload(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import mandates as mandates_module

    monkeypatch.setattr(mandates_module.ConsentValidator, "validate", lambda self, partner_id, consent_id: None)
    monkeypatch.setattr(
        mandates_module.RiskEngine,
        "score_mandate",
        lambda self, payload: {
            "risk_score": 0.12,
            "risk_level": RiskLevel.LOW,
            "reason_codes": ["LOW_RISK_SUFFICIENT_BALANCE"],
            "risk_driver_breakdown": {"balance_gap_score": 0.0},
            "rule_version": "v1",
        },
    )
    monkeypatch.setattr(
        mandates_module.RecommendationEngine,
        "recommend",
        lambda self, risk_level, payment_category: {
            "recommendation": "NO_ACTION",
            "allowed_actions": ["NO_ACTION", "SEND_INFORMATIONAL_CONFIRMATION"],
            "execution_boundary": ExecutionBoundary.RECOMMENDATION_ONLY,
            "requires_user_authorization": True,
        },
    )
    monkeypatch.setattr(
        mandates_module.AuditService,
        "create_event",
        lambda self, partner_id, decision_id, event_type, payload, **kwargs: SimpleNamespace(audit_id="AUDIT_123"),
    )
    monkeypatch.setattr(mandates_module.RiskDecisionRepository, "create", lambda self, decision: decision)

    response = client.post(
        "/api/v1/mandates/risk",
        json={
            "decision_id": "DECISION_FUNC_001",
            "mandate_ref": "MANDATE_FUNC_001",
            "user_ref": "USER_FUNC_001",
            "amount": 2500,
            "currency": "INR",
            "due_date": "2026-05-05",
            "payment_category": "UTILITY",
            "available_balance": 15000,
            "upcoming_outflows": 2000,
            "consent_id": "CONSENT_DEMO_001",
            "consent_status": "ACTIVE",
            "metadata": {"source": "functional-test"},
        },
        headers=IDEMPOTENCY_HEADERS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["decision_id"] == "DECISION_FUNC_001"
    assert body["risk_level"] == "LOW"
    assert body["recommendation"] == "NO_ACTION"
    assert body["audit_id"] == "AUDIT_123"
    assert response.headers["x-trace-id"] == body["trace_id"]


def test_recent_risk_decisions_endpoint_returns_summaries(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import mandates as mandates_module

    fake_decisions = [
        SimpleNamespace(
            decision_id="DECISION_FUNC_101",
            mandate_ref="MANDATE_FUNC_101",
            user_ref="USER_FUNC_101",
            risk_score=0.72,
            risk_level="HIGH",
            reason_codes=["INSUFFICIENT_BALANCE"],
            recommendation="SEND_NUDGE",
            execution_boundary="RECOMMENDATION_ONLY",
            trace_id="TRACE_101",
            risk_driver_breakdown={"balance_gap_score": 0.8},
            rule_version="v1",
            created_at=datetime(2026, 5, 1, 18, 40, 0),
        )
    ]
    monkeypatch.setattr(
        mandates_module.RiskDecisionRepository,
        "list_recent",
        lambda self, partner_id, limit=25: fake_decisions,
    )

    response = client.get("/api/v1/mandates/risk-decisions?limit=10")

    assert response.status_code == 200
    body = response.json()
    assert body[0]["decision_id"] == "DECISION_FUNC_101"
    assert body[0]["risk_level"] == "HIGH"
    assert body[0]["created_at"] == "2026-05-01T18:40:00"


def test_mandates_risk_returns_consent_error_when_consent_invalid(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.api.v1 import mandates as mandates_module

    def _raise_consent_error(self, partner_id: str, consent_id: str) -> None:
        raise ConsentValidationError("Consent context not found")

    monkeypatch.setattr(mandates_module.ConsentValidator, "validate", _raise_consent_error)

    response = client.post(
        "/api/v1/mandates/risk",
        json={
            "decision_id": "DECISION_FUNC_002",
            "mandate_ref": "MANDATE_FUNC_002",
            "user_ref": "USER_FUNC_002",
            "amount": 2500,
            "currency": "INR",
            "due_date": "2026-05-05",
            "payment_category": "UTILITY",
            "available_balance": 15000,
            "upcoming_outflows": 2000,
            "consent_id": "CONSENT_MISSING",
            "consent_status": "ACTIVE",
        },
        headers=IDEMPOTENCY_HEADERS,
    )

    assert response.status_code == 400
    body = response.json()
    assert body["code"] == "CONSENT_VALIDATION_ERROR"
    assert body["error"] == "Consent context not found"


def test_recommendation_endpoint_returns_validation_error_when_decision_missing(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.api.v1 import recommendations as recommendations_module

    monkeypatch.setattr(
        recommendations_module.RiskDecisionRepository,
        "get_by_decision_id",
        lambda self, decision_id, partner_id: None,
    )

    response = client.post(
        "/api/v1/recommendations/payment-action",
        json={
            "decision_id": "DECISION_UNKNOWN",
            "payment_category": "UTILITY",
            "amount": 3000,
            "currency": "INR",
            "mandate_ref": "MANDATE_003",
            "user_ref": "USER_003",
        },
        headers=IDEMPOTENCY_HEADERS,
    )

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert "Risk decision not found" in body["error"]


def test_audit_endpoint_returns_trail(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import audit as audit_module

    fake_events = [
        SimpleNamespace(
            audit_id="AUDIT_1",
            decision_id="DECISION_FUNC_005",
            event_type="RISK_DECISION_CREATED",
            event_payload={"risk_level": "LOW"},
            created_at=datetime(2026, 5, 1, 18, 35, 11),
        ),
        SimpleNamespace(
            audit_id="AUDIT_2",
            decision_id="DECISION_FUNC_005",
            event_type="PARTNER_HANDOFF_CREATED",
            event_payload={"handoff_id": "HANDOFF_1"},
            created_at=datetime(2026, 5, 1, 18, 36, 0),
        ),
    ]
    monkeypatch.setattr(
        audit_module.AuditRepository,
        "get_decision_audit",
        lambda self, decision_id, partner_id: fake_events,
    )

    response = client.get("/api/v1/audit/decisions/DECISION_FUNC_005")

    assert response.status_code == 200
    body = response.json()
    assert body["decision_id"] == "DECISION_FUNC_005"
    assert len(body["audit_trail"]) == 2
    assert body["audit_trail"][0]["event_type"] == "RISK_DECISION_CREATED"


def test_handoff_endpoint_returns_handoff_payload(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import handoffs as handoffs_module

    monkeypatch.setattr(
        handoffs_module.HandoffService,
        "create_handoff",
        lambda self, partner_id, decision_id, handoff_payload, trace_id, **kwargs: SimpleNamespace(
            handoff_id="HANDOFF_FUNC_001",
            decision_id=decision_id,
            status="PENDING",
        ),
    )

    response = client.post(
        "/api/v1/handoffs",
        json={"decision_id": "DECISION_FUNC_006", "handoff_payload": {"recommended_action": "SEND_NUDGE"}},
        headers=IDEMPOTENCY_HEADERS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["handoff_id"] == "HANDOFF_FUNC_001"
    assert body["status"] == "PENDING"


def test_tenants_create_and_get_return_tenant_payload(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import tenants as tenants_module

    monkeypatch.setattr(
        tenants_module.TenantService,
        "create_tenant",
        lambda self, partner_id, name, partner_type, branding, policy, api_key, **kwargs: SimpleNamespace(
            partner_id=partner_id,
            name=name,
            partner_type=partner_type,
            status="ACTIVE",
            branding='{"brand_name":"Demo Bank"}',
            policy='{"allowed_actions":["NO_ACTION"]}',
        ),
    )
    monkeypatch.setattr(
        tenants_module.TenantService,
        "get_tenant",
        lambda self, partner_id: SimpleNamespace(
            partner_id=partner_id,
            name="Demo Bank",
            partner_type="BANK",
            status="ACTIVE",
            branding='{"brand_name":"Demo Bank"}',
            policy='{"allowed_actions":["NO_ACTION"]}',
        ),
    )

    create_response = client.post(
        "/api/v1/tenants",
        json={
            "partner_id": "BANK_001",
            "name": "Demo Bank",
            "partner_type": "BANK",
            "branding": {"brand_name": "Demo Bank"},
            "policy": {"allowed_actions": ["NO_ACTION"]},
            "api_key": "demo-api-key",
        },
        headers=IDEMPOTENCY_HEADERS,
    )
    get_response = client.get("/api/v1/tenants/BANK_001")

    assert create_response.status_code == 200
    assert get_response.status_code == 200
    assert create_response.json()["partner_id"] == "BANK_001"
    assert get_response.json()["partner_id"] == "BANK_001"
