from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import app
from app.services.docs_chat_service import DocsChatService


def test_docs_chat_service_local_answer_mentions_sources() -> None:
    result = DocsChatService().answer("How do balance snapshots work?")

    assert result.mode == "local-rag"
    assert result.sources
    assert "Balance" in " ".join(result.sources)


def test_docs_chat_service_llm_falls_back_when_key_missing(monkeypatch) -> None:
    monkeypatch.setattr("app.services.docs_chat_service.settings.docs_chat_provider", "openai")
    monkeypatch.setattr("app.services.docs_chat_service.settings.openai_api_key", None)

    result = DocsChatService().answer("How do I authenticate?")

    assert result.mode == "local-rag"
    assert result.provider == "openai:fallback"


def test_docs_chat_service_openai_provider_with_mock(monkeypatch) -> None:
    monkeypatch.setattr("app.services.docs_chat_service.settings.docs_chat_provider", "openai")
    monkeypatch.setattr("app.services.docs_chat_service.settings.openai_api_key", SimpleNamespace(get_secret_value=lambda: "key"))
    monkeypatch.setattr("app.services.docs_chat_service.settings.docs_chat_model", "test-model")
    monkeypatch.setattr(DocsChatService, "post_json", lambda self, url, payload, headers: {"choices": [{"message": {"content": "Mocked LLM answer"}}]})

    result = DocsChatService().answer("How do I use idempotency?")

    assert result.mode == "llm"
    assert result.provider == "openai"
    assert result.answer == "Mocked LLM answer"


def test_docs_chat_rejects_non_http_provider_urls() -> None:
    service = DocsChatService()

    try:
        service.validate_outbound_url("file:///etc/passwd")
    except ValueError as exc:
        assert "http or https" in str(exc)
    else:
        raise AssertionError("Expected non-http provider URL to be rejected")


def test_docs_chat_endpoint_returns_response(monkeypatch) -> None:
    monkeypatch.setattr("app.main.init_db", lambda: None)
    monkeypatch.setattr("app.services.docs_chat_service.settings.docs_chat_provider", "local")

    with TestClient(app) as client:
        response = client.post("/api/v1/docs-chat/query", json={"question": "What is APIX risk scoring?"})

    assert response.status_code == 200
    assert response.json()["mode"] == "local-rag"
    assert response.json()["sources"]
