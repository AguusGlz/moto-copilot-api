from collections.abc import Sequence
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from moto_copilot.domains.chat.errors import RunInProgress
from moto_copilot.domains.chat.models import (
    Conversation,
    Message,
    MessageStatus,
    Role,
    Run,
    RunStatus,
)

# Un `run` más viejo quedó colgado, por ejemplo por una caída del servidor.
STALE_RUN_AFTER = timedelta(minutes=5)


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    output_tokens: int
    cost_usd: Decimal


class ChatRepository:
    """SQL del chat. No hace commit: la transacción la maneja quien lo usa."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_conversation(self, user_id: UUID) -> Conversation:
        conversation = Conversation(user_id=user_id)
        self._session.add(conversation)
        await self._session.flush()
        await self._session.refresh(conversation)
        return conversation

    async def list_conversations(self, user_id: UUID) -> Sequence[Conversation]:
        result = await self._session.scalars(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc(), Conversation.id)
        )
        return result.all()

    async def get_conversation(
        self, conversation_id: UUID, user_id: UUID, *, lock: bool = False
    ) -> Conversation | None:
        """Con `lock`, los envíos a la misma conversación pasan de a uno."""
        query = select(Conversation).where(
            Conversation.id == conversation_id, Conversation.user_id == user_id
        )
        return await self._session.scalar(query.with_for_update() if lock else query)

    async def touch_conversation(self, conversation_id: UUID, title: str | None = None) -> None:
        values: dict[str, object] = {"updated_at": func.now()}
        if title is not None:
            values["title"] = title
        await self._session.execute(
            update(Conversation).where(Conversation.id == conversation_id).values(values)
        )

    async def list_messages(self, conversation_id: UUID) -> Sequence[Message]:
        result = await self._session.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.position)
        )
        return result.all()

    async def last_messages(self, conversation_id: UUID, limit: int) -> Sequence[Message]:
        """Los últimos `limit` mensajes, del más viejo al más nuevo."""
        result = await self._session.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.position.desc())
            .limit(limit)
        )
        return result.all()[::-1]

    async def find_exchange(
        self, conversation_id: UUID, client_message_id: UUID
    ) -> Sequence[Message]:
        """El mensaje con ese identificador y los que siguen, en orden."""
        start = (
            select(Message.position)
            .where(
                Message.conversation_id == conversation_id,
                Message.client_message_id == client_message_id,
            )
            .scalar_subquery()
        )
        result = await self._session.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id, Message.position >= start)
            .order_by(Message.position)
        )
        return result.all()

    async def add_message(
        self,
        conversation_id: UUID,
        role: Role,
        content: str,
        *,
        status: MessageStatus = "complete",
        client_message_id: UUID | None = None,
        run_id: UUID | None = None,
    ) -> Message:
        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            status=status,
            client_message_id=client_message_id,
            run_id=run_id,
        )
        self._session.add(message)
        await self._session.flush()
        return message

    async def delete_message(self, message_id: UUID) -> None:
        await self._session.execute(delete(Message).where(Message.id == message_id))

    async def start_run(self, conversation_id: UUID, model: str) -> Run:
        await self._session.execute(
            update(Run)
            .where(
                Run.conversation_id == conversation_id,
                Run.status == "running",
                Run.started_at < func.now() - STALE_RUN_AFTER,
            )
            .values(status="failed", error_code="RUN_ABANDONED", finished_at=func.now())
        )
        run = Run(conversation_id=conversation_id, model=model)
        self._session.add(run)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            raise RunInProgress from exc
        return run

    async def finish_run(
        self,
        run_id: UUID,
        status: RunStatus,
        usage: Usage | None = None,
        error_code: str | None = None,
    ) -> bool:
        """Cierra el `run`. Devuelve `False` si ya estaba cerrado."""
        finished = await self._session.scalar(
            update(Run)
            .where(Run.id == run_id, Run.status == "running")
            .values(
                status=status,
                input_tokens=usage and usage.input_tokens,
                output_tokens=usage and usage.output_tokens,
                cost_usd=usage and usage.cost_usd,
                error_code=error_code,
                finished_at=func.now(),
            )
            .returning(Run.id)
        )
        return finished is not None

    async def request_stop(self, conversation_id: UUID) -> bool:
        """Pide detener la respuesta en curso. Devuelve `False` si no hay ninguna."""
        requested = await self._session.scalar(
            update(Run)
            .where(Run.conversation_id == conversation_id, Run.status == "running")
            .values(stop_requested_at=func.coalesce(Run.stop_requested_at, func.now()))
            .returning(Run.id)
        )
        return requested is not None

    async def stop_requested(self, run_id: UUID) -> bool:
        query = select(Run.id).where(Run.id == run_id, Run.stop_requested_at.is_not(None))
        return await self._session.scalar(query) is not None
