from app.agent.agent import agent


class ChatService:
    """
    Handles chat-related business logic.
    """

    async def process_message(
        self,
        message: str,
        tool: str = "auto",
        document_source: str | None = None,
    ) -> str:
        """
        Process the user's message using the AI Agent.

        If document_source is provided, the RAG pipeline
        will use that document as the active source.
        """

        message = message.strip()
        tool = tool.strip().lower()

        if document_source:
            document_source = (
                document_source.strip()
            )

        if not message:
            return "Please enter a message."

        return await agent.chat(
            message=message,
            selected_tool=tool,
            document_source=document_source,
        )


chat_service = ChatService()