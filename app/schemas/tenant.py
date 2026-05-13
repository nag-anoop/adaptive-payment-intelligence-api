from pydantic import BaseModel, Field
from app.core.enums import PartnerType


class TenantCreateRequest(BaseModel):
    partner_id: str = Field(..., min_length=3, max_length=64)
    name: str = Field(..., min_length=3, max_length=128)
    partner_type: PartnerType
    branding: dict | None = None
    policy: dict | None = None
    api_key: str | None = None
    scopes: list[str] | None = None
    rate_limit_per_minute: int = Field(default=120, ge=1, le=10000)


class TenantResponse(BaseModel):
    partner_id: str
    name: str
    partner_type: PartnerType
    status: str
    branding: dict | None = None
    policy: dict | None = None
