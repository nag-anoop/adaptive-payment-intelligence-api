from hashlib import sha256
from sqlalchemy.orm import Session
from app.models.idempotency_record import IdempotencyRecord


def compute_request_hash(body: dict | None) -> str:
    normalized = "" if body is None else str(sorted(body.items()))
    return sha256(normalized.encode()).hexdigest()


class IdempotencyRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, partner_id: str, endpoint: str, idempotency_key: str) -> IdempotencyRecord | None:
        return (
            self.db.query(IdempotencyRecord)
            .filter(
                IdempotencyRecord.partner_id == partner_id,
                IdempotencyRecord.endpoint == endpoint,
                IdempotencyRecord.idempotency_key == idempotency_key,
            )
            .first()
        )

    def create(self, partner_id: str, endpoint: str, idempotency_key: str, request_hash: str, response_body: dict) -> IdempotencyRecord:
        record = IdempotencyRecord(
            partner_id=partner_id,
            endpoint=endpoint,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            response_body=response_body,
            status="COMPLETED",
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record
