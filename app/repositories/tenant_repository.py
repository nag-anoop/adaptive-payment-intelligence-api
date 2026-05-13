import json
from sqlalchemy.orm import Session
from app.models.partner_tenant import PartnerTenant
from app.core.errors import ValidationError


class TenantRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, partner_id: str, name: str, partner_type: str, branding: dict | None = None, policy: dict | None = None) -> PartnerTenant:
        existing = self.db.query(PartnerTenant).filter(PartnerTenant.partner_id == partner_id).first()
        if existing:
            raise ValidationError(f"Partner tenant {partner_id} already exists")
        entity = PartnerTenant(
            partner_id=partner_id,
            name=name,
            partner_type=partner_type,
            status="ACTIVE",
            branding=json.dumps(branding) if branding is not None else None,
            policy=json.dumps(policy) if policy is not None else None,
        )
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def get_by_partner_id(self, partner_id: str) -> PartnerTenant | None:
        return self.db.query(PartnerTenant).filter(PartnerTenant.partner_id == partner_id).first()
