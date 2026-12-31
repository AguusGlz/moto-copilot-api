import asyncio
import logging
from collections.abc import AsyncGenerator, Sequence
from contextlib import aclosing
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

import anyio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from moto_copilot.domains.agents.guardrails import (
    FIXED_REPLIES,
    MIXED_INSTRUCTION,
    ScopeCheck,
    ScopeGuard,
)
from moto_copilot.domains.chat.context import HISTORY_LIMIT, build_turns
from moto_copilot.domains.chat.errors import ConversationNotFound, MessageSuperseded
from moto_copilot.domains.chat.events import (
    Event,
    MessageCompleted,
    MessageDelta,
    RunFailed,
    RunStarted,
)
from moto_copilot.domains.chat.models import Message, MessageStatus, RunStatus
from moto_copilot.domains.chat.repository import ChatRepository, Usage
from moto_copilot.shared.db.session import open_session
from moto_copilot.shared.http.errors import AppError
from moto_copilot.shared.llm.port import LLM, ChatTurn, Completed, LLMUnavailable, TextDelta
from moto_copilot.shared.llm.pricing import cost_usd

logger = logging.getLogger(__name__)

TITLE_LENGTH = 60

# Menos que `STALE_RUN_AFTER`: una respuesta viva nunca se toma por colgada.
ANSWER_TIMEOUT_SECONDS = 240

# Cada cuánto se mira si pidieron detener la respuesta.
STOP_POLL_SECONDS = 0.5
# Cuánto espera quien pide detener a que se guarde lo escrito.
STOP_WAIT_SECONDS = 5


@dataclass(frozen=True)
class Started:
    run_id: UUID
    turns: list[ChatTurn]


@dataclass(frozen=True)
class AlreadyAnswered:
    answer: Message


class StopRequested(Exception):
    """Pidieron detener la respuesta."""


# Lo que recibe quien responde. `None` marca el final y una excepción, un corte.
Inbox = asyncio.Queue[ScopeCheck | TextDelta | Completed | Exception | None]


class ChatService:
    """Responde un mensaje. No ocupa una conexión a la base mientras el modelo escribe."""

    def __init__(
        self,
        sessionmaker: async_sessionmaker[AsyncSession],
        llm: LLM,
        guard: ScopeGuard,
        *,
        system: str,
        request_id: str,
    ) -> None:
        self._sessionmaker = sessionmaker
        self._llm = llm
        self._guard = guard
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
        # Cada consulta a un modelo se cobra, aunque la respuesta no se complete.
        spent: list[Completed] = []
        blocked = False
        inbox: Inbox = asyncio.Queue()
        tasks: list[asyncio.Task[None]] = []
        try:
            yield RunStarted(run_id=run_id)
            answered = False
            deadline = asyncio.get_running_loop().time() + ANSWER_TIMEOUT_SECONDS
            tasks = [
                asyncio.create_task(self._generate(begun.turns, inbox)),
                asyncio.create_task(self._watch_stop(run_id, inbox)),
            ]
            while True:
                try:
                    async with asyncio.timeout_at(deadline):
                        item = await inbox.get()
                except TimeoutError as exc:
                    raise LLMUnavailable from exc
                if item is None:
                    break
                if isinstance(item, Exception):
                    raise item
                if isinstance(item, TextDelta):
                    written.append(item.text)
                    yield MessageDelta(text=item.text)
                elif isinstance(item, ScopeCheck):
                    spent.append(item.usage)
                    blocked = item.scope in FIXED_REPLIES
                else:
                    spent.append(item)
                    answered = True
            text = "".join(written)
            if not (answered or blocked) or not text.strip():
                raise LLMUnavailable
            # Ya está completa: se guarda aunque el cliente se vaya justo ahora.
            with anyio.CancelScope(shield=True):
                message = await self._complete(
                    conversation_id, run_id, text, spent, blocked=blocked
                )
            yield completed_event(message)
        except (asyncio.CancelledError, GeneratorExit):
            with anyio.CancelScope(shield=True):
                await self._stop(conversation_id, run_id, "".join(written), spent)
            raise
        except StopRequested:
            with anyio.CancelScope(shield=True):
                await cancel_all(tasks)
                await self._stop(conversation_id, run_id, "".join(written), spent)
        except Exception as exc:
            if isinstance(exc, AppError):
                code = exc.code
            else:
                code = "INTERNAL_ERROR"
                logger.exception("Error while answering, request_id=%s", self._request_id)
            with anyio.CancelScope(shield=True):
                await self._fail(run_id, code, spent)
            yield RunFailed(code=code, request_id=self._request_id)
        finally:
            await cancel_all(tasks)

    async def stop(self, conversation_id: UUID, user_id: UUID, client_message_id: UUID) -> None:
        """Pide detener la respuesta y espera a que quien la escribe la guarde."""
        deadline = asyncio.get_running_loop().time() + STOP_WAIT_SECONDS
        while True:
            async with open_session(self._sessionmaker) as session:
                repository = ChatRepository(session)
                if await repository.get_conversation(conversation_id, user_id) is None:
                    raise ConversationNotFound
                exchange = await repository.find_exchange(conversation_id, client_message_id)
                # Sin el mensaje, el envío todavía está en camino: hay que esperarlo.
                if exchange:
                    superseded = any(message.role == "user" for message in exchange[1:])
                    if superseded or not await repository.request_stop(conversation_id):
                        return
            if asyncio.get_running_loop().time() > deadline:
                return
            await asyncio.sleep(0.1)

    async def _generate(self, turns: list[ChatTurn], inbox: Inbox) -> None:
        try:
            check = await self._guard.check(turns[-1].content, turns[:-1])
            inbox.put_nowait(check)
            if reply := FIXED_REPLIES.get(check.scope):
                inbox.put_nowait(TextDelta(reply))
                inbox.put_nowait(None)
                return
            system = self._system
            if check.scope == "mixed":
                system = f"{system}\n\n{MIXED_INSTRUCTION}"
            async with aclosing(self._llm.stream(system=system, turns=turns)) as stream:
                async for item in stream:
                    inbox.put_nowait(item)
            inbox.put_nowait(None)
        except Exception as exc:
            inbox.put_nowait(exc)

    async def _watch_stop(self, run_id: UUID, inbox: Inbox) -> None:
        while True:
            await asyncio.sleep(STOP_POLL_SECONDS)
            try:
                async with open_session(self._sessionmaker) as session:
                    requested = await ChatRepository(session).stop_requested(run_id)
            except Exception:
                # Una falla pasajera de la base no corta la respuesta.
                logger.warning(
                    "Could not check for a stop request, run_id=%s", run_id, exc_info=True
                )
                continue
            if requested:
                inbox.put_nowait(StopRequested())
                return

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
        self,
        conversation_id: UUID,
        run_id: UUID,
        text: str,
        spent: Sequence[Completed],
        *,
        blocked: bool,
    ) -> Message:
        run_status: RunStatus = "blocked" if blocked else "completed"
        status: MessageStatus = "off_topic" if blocked else "complete"
        async with open_session(self._sessionmaker) as session:
            repository = ChatRepository(session)
            if not await repository.finish_run(run_id, run_status, total_usage(spent)):
                # Otro pedido lo dio por colgado y la conversación ya siguió.
                raise LLMUnavailable
            message = await repository.add_message(
                conversation_id, "assistant", text, status=status, run_id=run_id
            )
            await repository.touch_conversation(conversation_id)
            return message

    async def _stop(
        self, conversation_id: UUID, run_id: UUID, text: str, spent: Sequence[Completed]
    ) -> None:
        try:
            async with open_session(self._sessionmaker) as session:
                repository = ChatRepository(session)
                if (
                    await repository.finish_run(run_id, "stopped", total_usage(spent))
                    and text.strip()
                ):
                    await repository.add_message(
                        conversation_id, "assistant", text, status="stopped", run_id=run_id
                    )
                    await repository.touch_conversation(conversation_id)
        except Exception:
            logger.exception("Could not save the stopped answer, run_id=%s", run_id)

    async def _fail(self, run_id: UUID, code: str, spent: Sequence[Completed]) -> None:
        try:
            async with open_session(self._sessionmaker) as session:
                await ChatRepository(session).finish_run(
                    run_id, "failed", total_usage(spent), error_code=code
                )
        except Exception:
            # El cliente se entera igual, y el `run` se libera solo a los minutos.
            logger.exception("Could not close run_id=%s", run_id)


def total_usage(spent: Sequence[Completed]) -> Usage | None:
    if not spent:
        return None
    return Usage(
        sum(item.input_tokens for item in spent),
        sum(item.output_tokens for item in spent),
        sum(
            (cost_usd(item.model, item.input_tokens, item.output_tokens) for item in spent),
            Decimal(0),
        ),
    )


async def cancel_all(tasks: Sequence[asyncio.Task[None]]) -> None:
    for task in tasks:
        task.cancel()
    if tasks:
        with anyio.CancelScope(shield=True):
            await asyncio.wait(tasks)


def find_answer(exchange: Sequence[Message]) -> Message | None:
    if len(exchange) > 1 and exchange[1].role == "assistant":
        return exchange[1]
    return None


def completed_event(message: Message) -> MessageCompleted:
    outcome = "off_topic" if message.status == "off_topic" else "answered"
    return MessageCompleted(message_id=message.id, outcome=outcome)
