from collections.abc import Sequence
from itertools import dropwhile

from moto_copilot.domains.chat.models import Message
from moto_copilot.shared.llm.port import ChatTurn

# Mensajes anteriores que ve el modelo, además del que se está respondiendo.
HISTORY_LIMIT = 20


def build_turns(messages: Sequence[Message]) -> list[ChatTurn]:
    """Arma la conversación para el modelo, que exige empezar por el usuario."""
    from_user = dropwhile(lambda message: message.role != "user", messages)
    return [ChatTurn(message.role, message.content) for message in from_user]
