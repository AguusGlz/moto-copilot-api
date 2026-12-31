import asyncio
from collections.abc import AsyncGenerator, Callable, Sequence

from moto_copilot.shared.llm.port import (
    ChatTurn,
    Classified,
    Completed,
    LLMUnavailable,
    TextDelta,
)

DEMO_CHUNKS = [
    f"{word} "
    for word in (
        "Esta es una respuesta simulada, sin costo. Para hablar con el asistente real "
        "hay que configurar LLM_PROVIDER=claude."
    ).split()
]


class FakeLLM:
    """Responde siempre lo mismo. Sirve para los tests y para desarrollar sin costo."""

    model = "fake"

    def __init__(
        self, chunks: Sequence[str], fail_after: int | None = None, delay: float = 0
    ) -> None:
        self.chunks = chunks
        self.fail_after = fail_after
        self.delay = delay
        self.calls: list[list[ChatTurn]] = []
        self.systems: list[str] = []

    async def stream(
        self, *, system: str, turns: Sequence[ChatTurn]
    ) -> AsyncGenerator[TextDelta | Completed]:
        self.calls.append(list(turns))
        self.systems.append(system)
        for sent, chunk in enumerate(self.chunks):
            if sent == self.fail_after:
                raise LLMUnavailable
            await asyncio.sleep(self.delay)
            yield TextDelta(chunk)
        yield Completed(self.model, input_tokens=10, output_tokens=len(self.chunks))


class FakeClassifier:
    """Clasifica con una función, sin llamar a ningún modelo."""

    model = "fake"

    def __init__(self, decide: Callable[[str], str]) -> None:
        self.decide = decide
        self.error: Exception | None = None
        self.delay: float = 0
        self.calls: list[tuple[str, str]] = []

    async def classify(self, *, system: str, content: str, labels: Sequence[str]) -> Classified:
        self.calls.append((system, content))
        await asyncio.sleep(self.delay)
        if self.error:
            raise self.error
        return Classified(self.decide(content), Completed(self.model, 5, 1))
