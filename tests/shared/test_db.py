from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def test_session_uses_migrated_test_database(db_session: AsyncSession) -> None:
    name = await db_session.scalar(text("SELECT current_database()"))
    assert name is not None and name.endswith("_test")
    assert await db_session.scalar(text("SELECT to_regclass('alembic_version') IS NOT NULL"))


def test_models_match_migrations(database_url: str) -> None:
    config = Config(Path(__file__).parents[2] / "alembic.ini")
    config.attributes["database_url"] = database_url
    command.check(config)
