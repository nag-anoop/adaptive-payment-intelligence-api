from sqlalchemy.orm import Session
from app.models.consent_context import ConsentContext


class ConsentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, consent: ConsentContext) -> ConsentContext:
        self.db.add(consent)
        self.db.commit()
        self.db.refresh(consent)
        return consent

    def get_by_consent_id(self, consent_id: str, partner_id: str) -> ConsentContext | None:
        return (
            self.db.query(ConsentContext)
            .filter(ConsentContext.consent_id == consent_id, ConsentContext.partner_id == partner_id)
            .first()
        )
