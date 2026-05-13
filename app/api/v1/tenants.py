import json
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.schemas.tenant import TenantCreateRequest, TenantResponse
from app.db.session import get_db
from app.services.tenant_service import TenantService
from app.core.errors import ValidationError
from app.api.dependencies import idempotency_key, replay_or_store_response

router = APIRouter()


@router.post("/tenants", response_model=TenantResponse, tags=["tenants"])
def create_partner_tenant(
    request: TenantCreateRequest,
    db: Session = Depends(get_db),
    idem_key: str = Depends(idempotency_key),
) -> TenantResponse:
    def _build() -> TenantResponse:
        service = TenantService(db)
        tenant = service.create_tenant(
            partner_id=request.partner_id,
            name=request.name,
            partner_type=request.partner_type.value,
            branding=request.branding,
            policy=request.policy,
            api_key=request.api_key,
            scopes=request.scopes,
            rate_limit_per_minute=request.rate_limit_per_minute,
        )
        return TenantResponse(
            partner_id=tenant.partner_id,
            name=tenant.name,
            partner_type=tenant.partner_type,
            status=tenant.status,
            branding=json.loads(tenant.branding) if tenant.branding else None,
            policy=json.loads(tenant.policy) if tenant.policy else None,
        )

    return replay_or_store_response(db, request.partner_id, "/tenants", idem_key, request, _build)


@router.get("/tenants/{partner_id}", response_model=TenantResponse, tags=["tenants"])
def get_partner_tenant(partner_id: str, db: Session = Depends(get_db)) -> TenantResponse:
    service = TenantService(db)
    tenant = service.get_tenant(partner_id)
    if tenant is None:
        raise ValidationError("Tenant not found")
    return TenantResponse(
        partner_id=tenant.partner_id,
        name=tenant.name,
        partner_type=tenant.partner_type,
        status=tenant.status,
        branding=json.loads(tenant.branding) if tenant.branding else None,
        policy=json.loads(tenant.policy) if tenant.policy else None,
    )
