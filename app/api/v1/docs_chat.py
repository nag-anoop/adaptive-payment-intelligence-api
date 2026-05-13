from fastapi import APIRouter, Request

from app.schemas.docs_chat import DocsChatRequest, DocsChatResponse
from app.services.docs_chat_service import DocsChatService

router = APIRouter()


@router.post("/docs-chat/query", response_model=DocsChatResponse, tags=["docs-chat"])
def query_docs_chat(request: DocsChatRequest, request_obj: Request) -> DocsChatResponse:
    result = DocsChatService().answer(request.question)
    return DocsChatResponse(
        answer=result.answer,
        sources=result.sources,
        provider=result.provider,
        mode=result.mode,
        trace_id=request_obj.state.trace_id,
    )
