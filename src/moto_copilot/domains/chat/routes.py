from collections.abc import Sequence
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from moto_copilot.domains.chat.errors import ConversationNotFound
from moto_copilot.domains.chat.models import LOCAL_USER_ID, Conversation, Message
from moto_copilot.domains.chat.repository import ChatRepository
from moto_copilot.domains.chat.schemas import ConversationOut, MessageOut
from moto_copilot.shared.db.session import get_session

router = APIRouter(prefix="/v1/conversations", tags=["chat"])


def current_user_id() -> UUID:
    """Un solo usuario local, hasta que exista el login."""
    return LOCAL_USER_ID


# `scope="function"` hace el commit antes de responder. Por defecto sería después,
# y el siguiente pedido podría no ver lo que se acaba de guardar.
Session = Annotated[AsyncSession, Depends(get_session, scope="function")]


def get_repository(session: Session) -> ChatRepository:
    return ChatRepository(session)


UserId = Annotated[UUID, Depends(current_user_id)]
Repository = Annotated[ChatRepository, Depends(get_repository, scope="function")]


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
