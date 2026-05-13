from pydantic import BaseModel
from typing import Any


class BaseSchema(BaseModel):
    class Config:
        extra = "forbid"
        frozen = True


class ErrorResponse(BaseSchema):
    error: str
    code: str
    trace_id: str
    details: Any | None = None
