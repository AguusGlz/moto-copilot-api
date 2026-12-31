"""What the rest of the application knows about a language model."""

from collections.abc import AsyncGenerator, Sequence
from dataclasses import dataclass
from typing import Literal, Protocol

from moto_copilot.shared.http.errors import AppError


@dataclass(frozen=True)
class ChatTurn:
    role: Literal["user", "assistant"]
    content: str


@dataclass(frozen=True)
class TextDelta:
    text: str


@dataclass(frozen=True)
class Completed:
    """Closes a complete answer. If it does not arrive, the answer was cut."""

    model: str
    input_tokens: int
    output_tokens: int


class LLM(Protocol):
    @property
    def model(self) -> str: ...

    # It is a generator, not just an iterator, so `aclose()` can stop it.
    def stream(
        self, *, system: str, turns: Sequence[ChatTurn]
    ) -> AsyncGenerator[TextDelta | Completed]: ...


@dataclass(frozen=True)
class Classified:
    label: str
    usage: Completed


class Classifier(Protocol):
    @property
    def model(self) -> str: ...

    async def classify(self, *, system: str, content: str, labels: Sequence[str]) -> Classified:
        """Picks one of the labels. The caller must still check which one arrived."""
        ...


class LLMUnavailable(AppError):
    def __init__(self) -> None:
        super().__init__("LLM_UNAVAILABLE", "The assistant is not available", 503)


class LLMRefused(AppError):
    def __init__(self) -> None:
        super().__init__("LLM_REFUSED", "The assistant cannot answer that message", 422)
