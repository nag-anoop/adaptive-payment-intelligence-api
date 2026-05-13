from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.errors import ConsentValidationError, ValidationError
from app.models.balance_snapshot import BalanceSnapshot
from app.repositories.balance_repository import BalanceSnapshotRepository


class BalanceSnapshotService:
    def __init__(self, db: Session) -> None:
        self.repo = BalanceSnapshotRepository(db)

    def ingest(
        self,
        partner_id: str,
        user_ref: str,
        consent_id: str,
        available_balance: float,
        upcoming_outflows: float,
        currency: str,
        observed_at: datetime,
        source: str = "PARTNER_PROVIDED",
        freshness_seconds: int = 900,
        metadata: dict | None = None,
    ) -> BalanceSnapshot:
        if available_balance < 0 or upcoming_outflows < 0:
            raise ValidationError("Balance summary values cannot be negative")
        snapshot = BalanceSnapshot(
            partner_id=partner_id,
            user_ref=user_ref,
            consent_id=consent_id,
            available_balance=available_balance,
            upcoming_outflows=upcoming_outflows,
            currency=currency,
            observed_at=observed_at.replace(tzinfo=None) if observed_at.tzinfo else observed_at,
            source=source,
            freshness_seconds=freshness_seconds,
            metadata_json=metadata,
        )
        return self.repo.create(snapshot)

    def latest_valid_for_user(self, partner_id: str, user_ref: str, currency: str) -> BalanceSnapshot:
        snapshot = self.repo.latest_for_user(partner_id, user_ref)
        if snapshot is None:
            raise ValidationError("Balance summary required when request does not include balance fields")
        if snapshot.currency != currency:
            raise ValidationError("Latest balance summary currency does not match mandate currency")
        observed_at = snapshot.observed_at.replace(tzinfo=timezone.utc)
        age_seconds = (datetime.now(timezone.utc) - observed_at).total_seconds()
        if age_seconds > snapshot.freshness_seconds:
            raise ConsentValidationError("Latest balance summary is stale")
        return snapshot
