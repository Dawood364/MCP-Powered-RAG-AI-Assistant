from fastapi import APIRouter

from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
)

from app.services.chat_service import chat_service


router = APIRouter()


@router.post(
    "/chat",
    response_model=ChatResponse,
    tags=["Chat"],
)
async def chat(
    request: ChatRequest,
) -> ChatResponse:
    """
    Process an AI chat request.

    The request is forwarded to ChatService,
    which handles:
    - Normal AI chat
    - RAG
    - Calculator
    - Weather
    - GitHub
    - Gmail
    - Spotify

    If document_source is provided, RAG retrieval
    is restricted to that uploaded document.
    """

    response = await chat_service.process_message(
        message=request.message,
        tool=request.tool,
        document_source=request.document_source,
    )

    return ChatResponse(
        response=response,
    )