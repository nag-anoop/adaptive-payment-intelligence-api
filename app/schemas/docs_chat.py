from pydantic import BaseModel, Field


class DocsChatRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1200)


class DocsChatResponse(BaseModel):
    answer: str
    sources: list[str]
    provider: str
    mode: str
    trace_id: str
