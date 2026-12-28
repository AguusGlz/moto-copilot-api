import asyncio
from collections.abc import AsyncGenerator, Sequence

from moto_copilot.shared.llm.port import ChatTurn, Completed, LLMUnavailable, TextDelta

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

    async def stream(
        self, *, system: str, turns: Sequence[ChatTurn]
    ) -> AsyncGenerator[TextDelta | Completed]:
        self.calls.append(list(turns))
        for sent, chunk in enumerate(self.chunks):
            if sent == self.fail_after:
                raise LLMUnavailable
            await asyncio.sleep(self.delay)
            yield TextDelta(chunk)
        yield Completed(self.model, input_tokens=10, output_tokens=len(self.chunks))
