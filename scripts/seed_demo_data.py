import uuid
from app.db.session import init_db, SessionLocal
from app.repositories.tenant_repository import TenantRepository
from app.repositories.credential_repository import ApiCredentialRepository
from app.repositories.consent_repository import ConsentRepository
from app.core.security import compute_api_key_hash
from app.config import settings
from app.models.consent_context import ConsentContext


def seed() -> None:
    init_db()

    with SessionLocal() as db:
        tenant_repo = TenantRepository(db)
        credential_repo = ApiCredentialRepository(db)
        consent_repo = ConsentRepository(db)

        partner_id = settings.default_partner_id
        tenant = tenant_repo.get_by_partner_id(partner_id)
        if not tenant:
            tenant = tenant_repo.create(
                partner_id=partner_id,
                name="Demo Bank Tenant",
                partner_type="BANK",
                branding={"brand_name": "Demo Bank", "primary_color": "#004C8F"},
                policy={"allowed_actions": ["NO_ACTION", "SEND_NUDGE", "RECOMMEND_ADD_FUNDS"]},
            )
            print(f"Created tenant {partner_id}")
        else:
            print(f"Tenant {partner_id} already exists")

        credential = credential_repo.get_active_by_partner(partner_id)
        if not credential and settings.default_api_key:
            api_key_hash = compute_api_key_hash(
                settings.default_api_key.get_secret_value(),
                settings.api_key_salt.get_secret_value(),
            )
            credential_repo.create(partner_id, api_key_hash)
            print(f"Created API credential for {partner_id}")
        else:
            print(f"API credential for {partner_id} already exists")

        consent_id = "CONSENT_DEMO_001"
        existing_consent = consent_repo.get_by_consent_id(consent_id, partner_id)
        if not existing_consent:
            consent_repo.create(
                ConsentContext(
                    partner_id=partner_id,
                    user_ref="USER_DEMO_001",
                    consent_id=consent_id,
                    status="ACTIVE",
                    scope="RECURRING_PAYMENT",
                    metadata_json={"source": "demo_seed"},
                )
            )
            print(f"Created consent context {consent_id}")
        else:
            print(f"Consent context {consent_id} already exists")


if __name__ == "__main__":
    seed()
