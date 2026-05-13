from pydantic import BaseModel, Field


class HandoffRequest(BaseModel):
    decision_id: str = Field(..., min_length=3, max_length=128)
    handoff_payload: dict


class HandoffResponse(BaseModel):
    handoff_id: str
    decision_id: str
    status: str
    trace_id: str
