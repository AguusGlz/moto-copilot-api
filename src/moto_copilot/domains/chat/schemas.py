from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints

from moto_copilot.domains.chat.models import MessageStatus, Role


def reject_null_character(value: str) -> str:
    if "\x00" in value:
        raise ValueError("El texto tiene un carácter que no se puede guardar")
    return value


Content = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=4000),
    AfterValidator(reject_null_character),
]


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    role: Role
    content: str
    status: MessageStatus
    client_message_id: UUID | None
    created_at: datetime


class StopMessage(BaseModel):
    client_message_id: UUID


class SendMessage(BaseModel):
    client_message_id: UUID
    agent: str = "auto"
    content: Content
