import json
import logging
from collections.abc import AsyncGenerator, Sequence
from typing import Literal

from anthropic import AnthropicError, AsyncAnthropic
from anthropic.types import MessageParam

from moto_copilot.shared.llm.port import (
    ChatTurn,
    Classified,
    Completed,
    LLMRefused,
    LLMUnavailable,
    TextDelta,
)

logger = logging.getLogger(__name__)

Effort = Literal["low", "medium", "high", "xhigh", "max"]

# Incluye lo que el modelo razona antes de contestar.
MAX_TOKENS = 16_000
CLASSIFY_MAX_TOKENS = 2_000


def to_message(turn: ChatTurn) -> MessageParam:
    if turn.role == "user":
        return {"role": "user", "content": turn.content}
    return {"role": "assistant", "content": turn.content}


class ClaudeLLM:
    def __init__(self, client: AsyncAnthropic, *, model: str, effort: Effort) -> None:
        self._client = client
        self._effort = effort
        self.model = model

    async def stream(
        self, *, system: str, turns: Sequence[ChatTurn]
    ) -> AsyncGenerator[TextDelta | Completed]:
        try:
            async with self._client.messages.stream(
                model=self.model,
                max_tokens=MAX_TOKENS,
                system=system,
                messages=[to_message(turn) for turn in turns],
                output_config={"effort": self._effort},
            ) as stream:
                async for text in stream.text_stream:
                    yield TextDelta(text)
                message = await stream.get_final_message()
        # El SDK ya reintentó lo que se podía y traduce los errores de red.
        except AnthropicError as exc:
            logger.warning("Claude did not answer: %s", type(exc).__name__, exc_info=exc)
            raise LLMUnavailable from exc

        if message.stop_reason == "refusal":
            raise LLMRefused
        if message.stop_reason is None:
            logger.warning("Claude's answer ended without closing")
            raise LLMUnavailable
        yield Completed(self.model, message.usage.input_tokens, message.usage.output_tokens)


class ClaudeClassifier:
    """Elige una etiqueta con una respuesta estructurada."""

    def __init__(self, client: AsyncAnthropic, *, model: str) -> None:
        self._client = client
        self.model = model

    async def classify(self, *, system: str, content: str, labels: Sequence[str]) -> Classified:
        schema = {
            "type": "object",
            "properties": {"label": {"type": "string", "enum": list(labels)}},
            "required": ["label"],
            "additionalProperties": False,
        }
        try:
            message = await self._client.messages.create(
                model=self.model,
                max_tokens=CLASSIFY_MAX_TOKENS,
                system=system,
                messages=[{"role": "user", "content": content}],
                output_config={
                    "effort": "low",
                    "format": {"type": "json_schema", "schema": schema},
                },
            )
        except AnthropicError as exc:
            logger.warning("Claude did not classify: %s", type(exc).__name__, exc_info=exc)
            raise LLMUnavailable from exc

        if message.stop_reason == "refusal":
            raise LLMRefused
        text = next((b.text for b in reversed(message.content) if b.type == "text"), "")
        try:
            label = json.loads(text)["label"]
        except (ValueError, KeyError, TypeError) as exc:
            logger.warning("Invalid classification, stop_reason=%s", message.stop_reason)
            raise LLMUnavailable from exc
        if message.stop_reason != "end_turn" or label not in labels:
            logger.warning("Invalid classification, stop_reason=%s", message.stop_reason)
            raise LLMUnavailable
        usage = Completed(self.model, message.usage.input_tokens, message.usage.output_tokens)
        return Classified(label, usage)
