import asyncio
import logging
from collections.abc import AsyncGenerator, Sequence
from contextlib import aclosing
from dataclasses import dataclass
from uuid import UUID

import anyio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from moto_copilot.domains.chat.context import HISTORY_LIMIT, build_turns
from moto_copilot.domains.chat.errors import ConversationNotFound, MessageSuperseded
from moto_copilot.domains.chat.events import (
    Event,
    MessageCompleted,
    MessageDelta,
    RunFailed,
    RunStarted,
)
from moto_copilot.domains.chat.models import Message
from moto_copilot.domains.chat.repository import ChatRepository, Usage
from moto_copilot.shared.db.session import open_session
from moto_copilot.shared.http.errors import AppError
from moto_copilot.shared.llm.port import LLM, ChatTurn, Completed, LLMUnavailable, TextDelta
from moto_copilot.shared.llm.pricing import cost_usd

logger = logging.getLogger(__name__)

TITLE_LENGTH = 60

# Menos que `STALE_RUN_AFTER`: una respuesta viva nunca se toma por colgada.
ANSWER_TIMEOUT_SECONDS = 240


@dataclass(frozen=True)
class Started:
    run_id: UUID
    turns: list[ChatTurn]


@dataclass(frozen=True)
class AlreadyAnswered:
    answer: Message


class ChatService:
    """Responde un mensaje. No ocupa una conexión a la base mientras el modelo escribe."""

    def __init__(
        self,
        sessionmaker: async_sessionmaker[AsyncSession],
        llm: LLM,
        *,
        system: str,
        request_id: str,
    ) -> None:
        self._sessionmaker = sessionmaker
        self._llm = llm
        self._system = system
        self._request_id = request_id

    async def send(
        self, conversation_id: UUID, user_id: UUID, client_message_id: UUID, content: str
    ) -> AsyncGenerator[Event]:
        """Los errores previos al primer evento se lanzan; los demás son `RunFailed`.

        Quien lo consume debe cerrarlo con `aclose()`: si queda por la mitad, ahí
        se guarda lo que se llegó a escribir.
        """
        begun = await self._begin(conversation_id, user_id, client_message_id, content)
        if isinstance(begun, AlreadyAnswered):
            answer = begun.answer
            yield RunStarted(run_id=answer.run_id or answer.id)
            yield MessageDelta(text=answer.content)
            yield completed_event(answer)
            return

        run_id = begun.run_id
        written: list[str] = []
        try:
            yield RunStarted(run_id=run_id)
            usage: Completed | None = None
            async with aclosing(self._llm.stream(system=self._system, turns=begun.turns)) as stream:
                deadline = asyncio.get_running_loop().time() + ANSWER_TIMEOUT_SECONDS
                while True:
                    try:
                        async with asyncio.timeout_at(deadline):
                            item = await anext(stream, None)
                    except TimeoutError as exc:
                        raise LLMUnavailable from exc
                    if item is None:
                        break
                    if isinstance(item, TextDelta):
                        written.append(item.text)
                        yield MessageDelta(text=item.text)
                    else:
                        usage = item
            text = "".join(written)
            if usage is None or not text.strip():
                raise LLMUnavailable
            # Ya está completa: se guarda aunque el cliente se vaya justo ahora.
            with anyio.CancelScope(shield=True):
                message = await self._complete(conversation_id, run_id, text, usage)
            yield completed_event(message)
        except (asyncio.CancelledError, GeneratorExit):
            with anyio.CancelScope(shield=True):
                await self._stop(conversation_id, run_id, "".join(written))
            raise
        except Exception as exc:
            if isinstance(exc, AppError):
                code = exc.code
            else:
                code = "INTERNAL_ERROR"
                logger.exception("Error al responder, request_id=%s", self._request_id)
            with anyio.CancelScope(shield=True):
                await self._fail(run_id, code)
            yield RunFailed(code=code, request_id=self._request_id)

    async def _begin(
        self, conversation_id: UUID, user_id: UUID, client_message_id: UUID, content: str
    ) -> Started | AlreadyAnswered:
        async with open_session(self._sessionmaker) as session:
            repository = ChatRepository(session)
            if await repository.get_conversation(conversation_id, user_id, lock=True) is None:
                raise ConversationNotFound

            exchange = await repository.find_exchange(conversation_id, client_message_id)
            answer = find_answer(exchange)
            if answer is not None and answer.status != "stopped":
                return AlreadyAnswered(answer)

            run = await repository.start_run(conversation_id, self._llm.model)
            if exchange:
                # Reintento de un mensaje que quedó sin respuesta o con una cortada.
                if len(exchange) > (1 if answer is None else 2):
                    raise MessageSuperseded
                if answer is not None:
                    await repository.delete_message(answer.id)
                await repository.touch_conversation(conversation_id)
            else:
                is_first = not await repository.last_messages(conversation_id, 1)
                await repository.add_message(
                    conversation_id, "user", content, client_message_id=client_message_id
                )
                title = " ".join(content.split())[:TITLE_LENGTH] if is_first else None
                await repository.touch_conversation(conversation_id, title)
            messages = await repository.last_messages(conversation_id, HISTORY_LIMIT + 1)
            return Started(run.id, build_turns(messages))

    async def _complete(
        self, conversation_id: UUID, run_id: UUID, text: str, completed: Completed
    ) -> Message:
        usage = Usage(
            completed.input_tokens,
            completed.output_tokens,
            cost_usd(completed.model, completed.input_tokens, completed.output_tokens),
        )
        async with open_session(self._sessionmaker) as session:
            repository = ChatRepository(session)
            if not await repository.finish_run(run_id, "completed", usage):
                # Otro pedido lo dio por colgado y la conversación ya siguió.
                raise LLMUnavailable
            message = await repository.add_message(
                conversation_id, "assistant", text, run_id=run_id
            )
            await repository.touch_conversation(conversation_id)
            return message

    async def _stop(self, conversation_id: UUID, run_id: UUID, text: str) -> None:
        try:
            async with open_session(self._sessionmaker) as session:
                repository = ChatRepository(session)
                if await repository.finish_run(run_id, "stopped") and text.strip():
                    await repository.add_message(
                        conversation_id, "assistant", text, status="stopped", run_id=run_id
                    )
                    await repository.touch_conversation(conversation_id)
        except Exception:
            logger.exception("No se pudo guardar la respuesta detenida, run_id=%s", run_id)

    async def _fail(self, run_id: UUID, code: str) -> None:
        try:
            async with open_session(self._sessionmaker) as session:
                await ChatRepository(session).finish_run(run_id, "failed", error_code=code)
        except Exception:
            # El cliente se entera igual, y el `run` se libera solo a los minutos.
            logger.exception("No se pudo cerrar el run_id=%s", run_id)


def find_answer(exchange: Sequence[Message]) -> Message | None:
    if len(exchange) > 1 and exchange[1].role == "assistant":
        return exchange[1]
    return None


def completed_event(message: Message) -> MessageCompleted:
    outcome = "off_topic" if message.status == "off_topic" else "answered"
    return MessageCompleted(message_id=message.id, outcome=outcome)
