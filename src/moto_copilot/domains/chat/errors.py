from moto_copilot.shared.http.errors import AppError


class ConversationNotFound(AppError):
    def __init__(self) -> None:
        super().__init__("CONVERSATION_NOT_FOUND", "Conversación no encontrada", 404)


class RunInProgress(AppError):
    def __init__(self) -> None:
        super().__init__("RUN_IN_PROGRESS", "Ya hay una respuesta en curso", 409)


class AgentNotAvailable(AppError):
    def __init__(self) -> None:
        super().__init__("AGENT_NOT_AVAILABLE", "Agente no disponible", 422)


class MessageSuperseded(AppError):
    """Se reintenta un mensaje sin respuesta cuando la conversación ya siguió."""

    def __init__(self) -> None:
        super().__init__("MESSAGE_SUPERSEDED", "La conversación ya siguió con otro mensaje", 409)
