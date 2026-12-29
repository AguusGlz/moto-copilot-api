import asyncio

from alembic import context
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from moto_copilot.config import Settings

# Alembic solo ve las tablas de los modelos importados.
from moto_copilot.domains.chat import models as _chat_models  # noqa: F401
from moto_copilot.shared.db.base import Base

target_metadata = Base.metadata


def get_url() -> str:
    # Los tests pasan su propia base; en el resto de los casos sale del entorno.
    url: str | None = context.config.attributes.get("database_url")
    return url or Settings().database_url


def run_offline() -> None:
    context.configure(url=get_url(), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_online() -> None:
    engine = create_async_engine(get_url(), poolclass=NullPool)
    async with engine.connect() as connection:
        await connection.run_sync(run_migrations)
    await engine.dispose()


if context.is_offline_mode():
    run_offline()
else:
    asyncio.run(run_online())
