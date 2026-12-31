from collections.abc import Sequence
from itertools import dropwhile

from moto_copilot.domains.chat.models import Message
from moto_copilot.shared.llm.port import ChatTurn

# Earlier messages the model sees, besides the one being answered.
HISTORY_LIMIT = 20


def build_turns(messages: Sequence[Message]) -> list[ChatTurn]:
    """Builds the conversation for the model, which must start with the user."""
    from_user = dropwhile(lambda message: message.role != "user", messages)
    return [ChatTurn(message.role, message.content) for message in from_user]
