"""Eventos que recibe el front mientras se genera una respuesta."""

from typing import ClassVar, Literal
from uuid import UUID

from pydantic import BaseModel

Outcome = Literal["answered", "off_topic"]


class RunStarted(BaseModel):
    event: ClassVar = "run.started"
    run_id: UUID


class MessageDelta(BaseModel):
    event: ClassVar = "message.delta"
    text: str


class MessageCompleted(BaseModel):
    event: ClassVar = "message.completed"
    message_id: UUID
    outcome: Outcome
    # Vacío hasta que el asistente consulte fuentes.
    sources: list[str] = []


class RunFailed(BaseModel):
    event: ClassVar = "run.failed"
    code: str
    request_id: str


Event = RunStarted | MessageDelta | MessageCompleted | RunFailed


def encode(event: Event) -> str:
    # El JSON no tiene saltos de línea, así que siempre entra en un solo `data`.
    return f"event: {event.event}\ndata: {event.model_dump_json()}\n\n"
