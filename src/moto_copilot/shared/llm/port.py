"""Lo que el resto de la aplicación conoce de un modelo de lenguaje."""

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
    """Cierra una respuesta completa. Si no llega, la respuesta quedó cortada."""

    model: str
    input_tokens: int
    output_tokens: int


class LLM(Protocol):
    @property
    def model(self) -> str: ...

    # Es un generador, y no solo un iterador, para poder cortarlo con `aclose()`.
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
        """Elige una de las etiquetas. Quien lo usa igual debe comprobar cuál llegó."""
        ...


class LLMUnavailable(AppError):
    def __init__(self) -> None:
        super().__init__("LLM_UNAVAILABLE", "El asistente no está disponible", 503)


class LLMRefused(AppError):
    def __init__(self) -> None:
        super().__init__("LLM_REFUSED", "El asistente no puede responder ese mensaje", 422)
