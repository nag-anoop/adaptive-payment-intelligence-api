import json
from sqlalchemy.orm import Session
from app.repositories.tenant_repository import TenantRepository
from app.repositories.credential_repository import ApiCredentialRepository
from app.core.security import compute_api_key_hash
from app.config import settings


class TenantService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.tenant_repo = TenantRepository(db)
        self.credential_repo = ApiCredentialRepository(db)

    def create_tenant(
        self,
        partner_id: str,
        name: str,
        partner_type: str,
        branding: dict | None = None,
        policy: dict | None = None,
        api_key: str | None = None,
        scopes: list[str] | None = None,
        rate_limit_per_minute: int = 120,
    ):
        tenant = self.tenant_repo.create(partner_id, name, partner_type, branding, policy)
        if api_key:
            api_key_hash = compute_api_key_hash(api_key, settings.api_key_salt.get_secret_value())
            self.credential_repo.create(partner_id, api_key_hash, scopes=scopes, rate_limit_per_minute=rate_limit_per_minute)
        return tenant

    def get_tenant(self, partner_id: str):
        return self.tenant_repo.get_by_partner_id(partner_id)
