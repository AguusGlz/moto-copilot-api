"""Events the front end receives while an answer is generated."""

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
    # Empty until the assistant looks up sources.
    sources: list[str] = []


class RunFailed(BaseModel):
    event: ClassVar = "run.failed"
    code: str
    request_id: str


Event = RunStarted | MessageDelta | MessageCompleted | RunFailed


def encode(event: Event) -> str:
    # The JSON has no line breaks, so it always fits in a single `data`.
    return f"event: {event.event}\ndata: {event.model_dump_json()}\n\n"
