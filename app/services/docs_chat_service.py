import json
import urllib.request
from dataclasses import dataclass
from urllib.parse import urlparse
from urllib.error import URLError

from app.config import settings


DOCS_CORPUS = [
    {
        "title": "Non-execution boundary",
        "text": "APIX does not move money, execute debits, register or modify mandates directly, collect UPI PINs, store payment credentials, pool funds, settle partner funds, or scrape bank accounts. It returns recommendations, explanations, audit evidence, and partner handoffs.",
    },
    {
        "title": "Authentication and idempotency",
        "text": "Protected endpoints require X-Partner-Id and X-API-Key. Mutating POST endpoints require X-Idempotency-Key. Same key with same body replays the stored response. Same key with a different body returns IDEMPOTENCY_CONFLICT.",
    },
    {
        "title": "Balance snapshots",
        "text": "Partners push sanitized balance summaries to POST /balances/snapshots with user_ref, consent_id, available_balance, upcoming_outflows, currency, observed_at, and freshness_seconds. APIX does not fetch bank data directly. Risk scoring can use the latest fresh snapshot when available_balance is omitted.",
    },
    {
        "title": "Risk scoring",
        "text": "POST /mandates/risk validates consent, scores a single mandate, generates a recommendation, writes audit evidence, and returns risk_score, risk_level, reason_codes, recommendation, execution_boundary, audit_id, trace_id, and risk_driver_breakdown.",
    },
    {
        "title": "Batch risk",
        "text": "POST /mandates/batch-risk scores up to 100 mandate inputs and returns count, high_risk_count, value_at_risk, and per-mandate decisions. It is used by bank operations and collection planning workflows.",
    },
    {
        "title": "Nudges and explanations",
        "text": "POST /nudges/generate creates safe template-based messages. POST /explanations returns audience-specific explanations for END_USER, BANK_OPS, COMPLIANCE, or PARTNER_ADMIN.",
    },
    {
        "title": "Audit and handoff",
        "text": "POST /handoffs creates a non-execution handoff into partner-controlled flows. GET /audit/decisions/{decision_id} returns the partner-scoped audit timeline for a decision.",
    },
]


@dataclass(frozen=True)
class DocsChatResult:
    answer: str
    sources: list[str]
    provider: str
    mode: str


class DocsChatService:
    SYSTEM_PROMPT = (
        "You are APIX Docs Assistant. Answer only using the provided APIX documentation context. "
        "Be concise, practical, and include endpoint names when relevant. "
        "If the answer is not in context, say you do not know from the bundled documentation. "
        "Never claim APIX can execute payments, collect UPI PINs, store credentials, or fetch bank data directly."
    )

    def answer(self, question: str) -> DocsChatResult:
        hits = self.retrieve(question)
        provider = (settings.docs_chat_provider or "local").lower().strip() or "local"
        if provider == "local":
            return self.local_answer(question, hits)
        try:
            answer = self.llm_answer(provider, question, hits)
            return DocsChatResult(
                answer=answer,
                sources=[hit["title"] for hit in hits],
                provider=provider,
                mode="llm",
            )
        except Exception:
            return self.local_answer(question, hits, provider=f"{provider}:fallback")

    def retrieve(self, question: str, limit: int = 4) -> list[dict]:
        query_tokens = set(self.tokenize(question))
        scored = []
        for index, doc in enumerate(DOCS_CORPUS):
            text_tokens = set(self.tokenize(f"{doc['title']} {doc['text']}"))
            score = len(query_tokens.intersection(text_tokens))
            if score:
                scored.append((score, index, doc))
        sorted_scored = sorted(scored, key=lambda item: (-item[0], item[1]))
        result = [doc for _, _, doc in sorted_scored[:limit]]
        if not result:
            result = [DOCS_CORPUS[0]]
        return result

    def local_answer(self, question: str, hits: list[dict], provider: str = "local") -> DocsChatResult:
        answer = "\n\n".join(f"{hit['title']}: {hit['text']}" for hit in hits)
        return DocsChatResult(
            answer=answer,
            sources=[hit["title"] for hit in hits],
            provider=provider,
            mode="local-rag",
        )

    def llm_answer(self, provider: str, question: str, hits: list[dict]) -> str:
        context = "\n\n".join(f"Source: {hit['title']}\n{hit['text']}" for hit in hits)
        if provider == "openai":
            return self.chat_completions(
                base_url=settings.openai_base_url,
                api_key=self.required_key(settings.openai_api_key, "OPENAI_API_KEY"),
                model=settings.docs_chat_model or "gpt-4o-mini",
                question=question,
                context=context,
            )
        if provider == "groq":
            return self.chat_completions(
                base_url=settings.groq_base_url,
                api_key=self.required_key(settings.groq_api_key, "GROQ_API_KEY"),
                model=settings.docs_chat_model or "llama-3.1-8b-instant",
                question=question,
                context=context,
            )
        if provider == "gemini":
            return self.gemini(
                base_url=settings.gemini_base_url,
                api_key=self.required_key(settings.gemini_api_key, "GEMINI_API_KEY"),
                model=settings.docs_chat_model or "gemini-1.5-flash",
                question=question,
                context=context,
            )
        if provider == "ollama":
            return self.ollama(
                base_url=settings.ollama_base_url,
                model=settings.docs_chat_model or "llama3.1",
                question=question,
                context=context,
            )
        return self.local_answer(question, hits, provider="local").answer

    def chat_completions(self, base_url: str, api_key: str, model: str, question: str, context: str) -> str:
        payload = {
            "model": model,
            "temperature": settings.docs_chat_temperature,
            "messages": [
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": f"Context:\n{context}\n\nQuestion:\n{question}"},
            ],
        }
        data = self.post_json(
            url=f"{base_url.rstrip('/')}/chat/completions",
            payload=payload,
            headers={"Authorization": f"Bearer {api_key}"},
        )
        return data["choices"][0]["message"]["content"]

    def gemini(self, base_url: str, api_key: str, model: str, question: str, context: str) -> str:
        payload = {
            "systemInstruction": {"parts": [{"text": self.SYSTEM_PROMPT}]},
            "contents": [{"role": "user", "parts": [{"text": f"Context:\n{context}\n\nQuestion:\n{question}"}]}],
            "generationConfig": {"temperature": settings.docs_chat_temperature},
        }
        data = self.post_json(
            url=f"{base_url.rstrip('/')}/models/{model}:generateContent?key={api_key}",
            payload=payload,
            headers={},
        )
        parts = data["candidates"][0]["content"]["parts"]
        return "\n".join(part.get("text", "") for part in parts).strip()

    def ollama(self, base_url: str, model: str, question: str, context: str) -> str:
        payload = {
            "model": model,
            "stream": False,
            "messages": [
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": f"Context:\n{context}\n\nQuestion:\n{question}"},
            ],
        }
        data = self.post_json(url=f"{base_url.rstrip('/')}/api/chat", payload=payload, headers={})
        return data["message"]["content"]

    def post_json(self, url: str, payload: dict, headers: dict) -> dict:
        self.validate_outbound_url(url)
        body = json.dumps(payload).encode()
        request = urllib.request.Request(
            url=url,
            data=body,
            headers={"Content-Type": "application/json", **headers},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:  # nosec B310
                return json.loads(response.read().decode())
        except URLError as exc:
            raise ConnectionError(f"Failed to send docs chat request to {url}: {exc}") from exc

    def validate_outbound_url(self, url: str) -> None:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("DOCS_CHAT provider URL must use http or https")

    def required_key(self, secret, name: str) -> str:
        if secret is None:
            raise ValueError(f"{name} is required")
        if hasattr(secret, "get_secret_value"):
            return secret.get_secret_value()
        return str(secret)

    def tokenize(self, text: str) -> list[str]:
        return [token for token in "".join(char.lower() if char.isalnum() else " " for char in text).split() if token]
