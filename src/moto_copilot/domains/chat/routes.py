from collections.abc import AsyncGenerator, Sequence
from contextlib import aclosing
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from moto_copilot.domains.chat.errors import AgentNotAvailable, ConversationNotFound
from moto_copilot.domains.chat.events import Event, encode
from moto_copilot.domains.chat.models import LOCAL_USER_ID, Conversation, Message
from moto_copilot.domains.chat.repository import ChatRepository
from moto_copilot.domains.chat.schemas import (
    ConversationOut,
    MessageOut,
    SendMessage,
    StopMessage,
)
from moto_copilot.domains.chat.service import ChatService
from moto_copilot.shared.db.session import get_session
from moto_copilot.shared.http.event_stream import EventStreamResponse
from moto_copilot.shared.http.request_id import get_request_id

router = APIRouter(prefix="/v1/conversations", tags=["chat"])


def current_user_id() -> UUID:
    """Un solo usuario local, hasta que exista el login."""
    return LOCAL_USER_ID


# `scope="function"` hace el commit antes de responder. Por defecto sería después,
# y el siguiente pedido podría no ver lo que se acaba de guardar.
Session = Annotated[AsyncSession, Depends(get_session, scope="function")]


def get_repository(session: Session) -> ChatRepository:
    return ChatRepository(session)


def get_service(request: Request) -> ChatService:
    state = request.app.state
    return ChatService(
        state.sessionmaker,
        state.llm,
        state.scope_guard,
        system=state.chat_prompt,
        request_id=get_request_id(request),
    )


UserId = Annotated[UUID, Depends(current_user_id)]
Repository = Annotated[ChatRepository, Depends(get_repository, scope="function")]
Service = Annotated[ChatService, Depends(get_service)]


@router.post("", status_code=201, response_model=ConversationOut)
async def create_conversation(user_id: UserId, repository: Repository) -> Conversation:
    return await repository.create_conversation(user_id)


@router.get("", response_model=list[ConversationOut])
async def list_conversations(user_id: UserId, repository: Repository) -> Sequence[Conversation]:
    return await repository.list_conversations(user_id)


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
async def list_messages(
    conversation_id: UUID, user_id: UserId, repository: Repository
) -> Sequence[Message]:
    if await repository.get_conversation(conversation_id, user_id) is None:
        raise ConversationNotFound
    return await repository.list_messages(conversation_id)


@router.post(
    "/{conversation_id}/messages",
    status_code=200,
    response_class=EventStreamResponse,
    responses={200: {"model": Event, "description": "Un evento SSE por cada avance"}},
)
async def send_message(
    conversation_id: UUID, body: SendMessage, user_id: UserId, service: Service
) -> EventStreamResponse:
    if body.agent != "auto":
        raise AgentNotAvailable
    events = encode_all(
        service.send(conversation_id, user_id, body.client_message_id, body.content)
    )
    # Con el primer evento ya se sabe si el mensaje se acepta. Antes de eso, un
    # error todavía puede responderse con su propio estado HTTP.
    return EventStreamResponse(await anext(events), events)


@router.post("/{conversation_id}/messages/stop", status_code=204)
async def stop_message(
    conversation_id: UUID, body: StopMessage, user_id: UserId, service: Service
) -> None:
    """Detiene la respuesta a un mensaje y espera a que se guarde lo escrito.

    Cortar la conexión también la detiene, pero un proxy puede no avisar del corte.
    """
    await service.stop(conversation_id, user_id, body.client_message_id)


async def encode_all(events: AsyncGenerator[Event]) -> AsyncGenerator[str]:
    async with aclosing(events):
        async for event in events:
            yield encode(event)
