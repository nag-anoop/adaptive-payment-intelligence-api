from sqlalchemy.orm import Session
from app.models.api_credential import ApiCredential


class ApiCredentialRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_active_by_partner(self, partner_id: str) -> ApiCredential | None:
        return (
            self.db.query(ApiCredential)
            .filter(ApiCredential.partner_id == partner_id, ApiCredential.status == "ACTIVE")
            .first()
        )

    def create(
        self,
        partner_id: str,
        api_key_hash: str,
        scopes: list[str] | None = None,
        rate_limit_per_minute: int = 120,
    ) -> ApiCredential:
        credential = ApiCredential(
            partner_id=partner_id,
            api_key_hash=api_key_hash,
            status="ACTIVE",
            scopes=scopes or ["*"],
            rate_limit_per_minute=rate_limit_per_minute,
        )
        self.db.add(credential)
        self.db.commit()
        self.db.refresh(credential)
        return credential
