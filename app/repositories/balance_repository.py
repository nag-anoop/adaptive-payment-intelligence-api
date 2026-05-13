from sqlalchemy.orm import Session

from app.models.balance_snapshot import BalanceSnapshot


class BalanceSnapshotRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, snapshot: BalanceSnapshot) -> BalanceSnapshot:
        self.db.add(snapshot)
        self.db.commit()
        self.db.refresh(snapshot)
        return snapshot

    def latest_for_user(self, partner_id: str, user_ref: str) -> BalanceSnapshot | None:
        return (
            self.db.query(BalanceSnapshot)
            .filter(BalanceSnapshot.partner_id == partner_id, BalanceSnapshot.user_ref == user_ref)
            .order_by(BalanceSnapshot.observed_at.desc(), BalanceSnapshot.created_at.desc())
            .first()
        )
