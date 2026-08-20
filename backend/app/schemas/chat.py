from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """
    Request body for the chat endpoint.
    """

    message: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="User message",
    )

    tool: str = Field(
        default="auto",
        description=(
            "Selected tool. "
            "Use 'auto' for automatic tool selection."
        ),
    )

    document_source: str | None = Field(
        default=None,
        description=(
            "Name of the uploaded document to use "
            "for document-based questions."
        ),
    )


class ChatResponse(BaseModel):
    """
    Response returned by the chat endpoint.
    """

    response: str