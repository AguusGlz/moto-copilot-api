from moto_copilot.shared.http.errors import AppError


class ConversationNotFound(AppError):
    def __init__(self) -> None:
        super().__init__("CONVERSATION_NOT_FOUND", "Conversation not found", 404)


class RunInProgress(AppError):
    def __init__(self) -> None:
        super().__init__("RUN_IN_PROGRESS", "An answer is already in progress", 409)


class AgentNotAvailable(AppError):
    def __init__(self) -> None:
        super().__init__("AGENT_NOT_AVAILABLE", "Agent not available", 422)


class MessageSuperseded(AppError):
    """Se reintenta un mensaje sin respuesta cuando la conversación ya siguió."""

    def __init__(self) -> None:
        super().__init__("MESSAGE_SUPERSEDED", "The conversation has already moved on", 409)
