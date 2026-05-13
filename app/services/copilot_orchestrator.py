from sqlalchemy.orm import Session

from app.core.errors import ComplianceViolationError
from app.repositories.risk_repository import RiskDecisionRepository
from app.services.policy_rag_service import PolicyRagService


class CopilotOrchestrator:
    def __init__(self, db: Session) -> None:
        self.db = db

    def answer(self, partner_id: str, query: str) -> dict:
        blocked_phrases = ["execute payment", "debit account", "collect upi pin", "modify mandate directly"]
        if any(phrase in query.lower() for phrase in blocked_phrases):
            raise ComplianceViolationError("Copilot cannot assist with payment execution or credential collection")
        recent = RiskDecisionRepository(self.db).list_recent(partner_id, 3)
        policy_hits = PolicyRagService(self.db).search(partner_id, query, 3)
        risk_lines = [
            f"{item.decision_id}: {item.risk_level} risk, recommendation {item.recommendation}"
            for item in recent
        ]
        policy_lines = [hit["text"][:180] for hit in policy_hits if hit["score"] > 0]
        answer = "I can summarize stored decisions and policy context only. "
        if risk_lines:
            answer += "Recent decisions: " + "; ".join(risk_lines) + ". "
        if policy_lines:
            answer += "Relevant policy context: " + " | ".join(policy_lines) + ". "
        answer += "No payment execution action is available in APIX."
        return {
            "answer": answer,
            "sources": {
                "risk_decisions": [str(item.decision_id) for item in recent],
                "knowledge_chunks": [hit["chunk_id"] for hit in policy_hits],
            },
            "execution_boundary": "RECOMMENDATION_ONLY",
            "requires_user_authorization": False,
        }
