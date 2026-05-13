from app.repositories.consent_repository import ConsentRepository
from app.core.errors import ConsentValidationError
from app.core.enums import ConsentStatus
from sqlalchemy.orm import Session


class ConsentValidator:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ConsentRepository(db)

    def validate(self, partner_id: str, consent_id: str) -> None:
        consent = self.repo.get_by_consent_id(consent_id, partner_id)
        if consent is None:
            raise ConsentValidationError("Consent context not found")
        if consent.status != ConsentStatus.ACTIVE:
            raise ConsentValidationError(f"Consent status is {consent.status}")
