import hashlib
import json
from dataclasses import dataclass

from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.core.errors import IdempotencyConflictError
from app.repositories.idempotency_repository import IdempotencyRepository


@dataclass(frozen=True)
class IdempotencyReplay:
    response_body: dict


def stable_request_hash(body: object) -> str:
    normalized = json.dumps(jsonable_encoder(body), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(normalized.encode()).hexdigest()


class IdempotencyService:
    def __init__(self, db: Session) -> None:
        self.repo = IdempotencyRepository(db)

    def get_replay_or_conflict(
        self,
        partner_id: str,
        endpoint: str,
        idempotency_key: str,
        request_body: object,
    ) -> IdempotencyReplay | None:
        existing = self.repo.get(partner_id, endpoint, idempotency_key)
        if existing is None:
            return None
        request_hash = stable_request_hash(request_body)
        if existing.request_hash != request_hash:
            raise IdempotencyConflictError()
        return IdempotencyReplay(response_body=dict(existing.response_body))

    def store(
        self,
        partner_id: str,
        endpoint: str,
        idempotency_key: str,
        request_body: object,
        response_body: dict,
    ) -> None:
        self.repo.create(
            partner_id=partner_id,
            endpoint=endpoint,
            idempotency_key=idempotency_key,
            request_hash=stable_request_hash(request_body),
            response_body=response_body,
        )
