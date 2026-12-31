import asyncio
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from moto_copilot.domains.chat.errors import RunInProgress
from moto_copilot.domains.chat.models import LOCAL_USER_ID
from moto_copilot.domains.chat.repository import ChatRepository


async def test_only_one_simultaneous_run_wins(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    async with sessionmaker.begin() as session:
        conversation = await ChatRepository(session).create_conversation(LOCAL_USER_ID)

    async def start() -> UUID:
        async with sessionmaker.begin() as session:
            run = await ChatRepository(session).start_run(conversation.id, "fake")
            await asyncio.sleep(0.05)
            return run.id

    results = await asyncio.gather(start(), start(), return_exceptions=True)
    assert {type(r) for r in results} == {UUID, RunInProgress}
