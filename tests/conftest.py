import os
from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from moto_copilot.config import Settings
from moto_copilot.main import create_app
from moto_copilot.shared.llm.fake import FakeClassifier, FakeLLM

ROOT = Path(__file__).parent.parent
DEFAULT_TEST_DATABASE_URL = "postgresql+asyncpg://moto:moto@127.0.0.1:5432/moto_copilot_test"
UNREACHABLE_DATABASE_URL = "postgresql+asyncpg://moto:moto@127.0.0.1:1/moto_copilot_test"


@pytest.fixture(scope="session")
def database_url() -> str:
    """URL de la base de pruebas, con las migraciones aplicadas."""
    url = os.environ.get("TEST_DATABASE_URL", DEFAULT_TEST_DATABASE_URL)
    name = make_url(url).database or ""
    if not name.endswith("_test"):
        pytest.exit(f"TEST_DATABASE_URL must point to a *_test database, not {name!r}")

    config = Config(ROOT / "alembic.ini")
    config.attributes["database_url"] = url
    command.upgrade(config, "head")
    return url


def build_settings(database_url: str) -> Settings:
    # Sin .env: los tests no dependen de la configuración local.
    return Settings(_env_file=None, database_url=database_url)


async def open_client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=transport, base_url="http://test") as client,
    ):
        yield client


@pytest.fixture
async def sessionmaker(database_url: str) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """Sesiones con commits reales. Cada test empieza sin conversaciones."""
    engine = create_async_engine(database_url)
    async with engine.begin() as connection:
        await connection.execute(text("TRUNCATE conversations CASCADE"))
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
def llm() -> FakeLLM:
    return FakeLLM(["It depends ", "on ", "use."])


@pytest.fixture
def classifier() -> FakeClassifier:
    return FakeClassifier(lambda _: "in_scope")


@pytest.fixture
def app(
    database_url: str,
    sessionmaker: async_sessionmaker[AsyncSession],
    llm: FakeLLM,
    classifier: FakeClassifier,
) -> FastAPI:
    return create_app(build_settings(database_url), llm, classifier)


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    async for client in open_client(app):
        yield client


@pytest.fixture
async def client_without_db() -> AsyncIterator[httpx.AsyncClient]:
    async for client in open_client(create_app(build_settings(UNREACHABLE_DATABASE_URL))):
        yield client


@pytest.fixture
async def client_with_broken_route() -> AsyncIterator[httpx.AsyncClient]:
    app = create_app(build_settings(UNREACHABLE_DATABASE_URL))

    @app.get("/boom")
    async def boom() -> None:
        raise RuntimeError("secret")

    @app.get("/items/{item_id}")
    async def item(item_id: int) -> int:
        return item_id

    async for client in open_client(app):
        yield client


@pytest.fixture
async def db_session(database_url: str) -> AsyncIterator[AsyncSession]:
    """Sesión que deshace todo al terminar, aunque el test haga commit."""
    engine = create_async_engine(database_url)
    async with engine.connect() as connection:
        transaction = await connection.begin()
        async with AsyncSession(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        ) as session:
            yield session
        await transaction.rollback()
    await engine.dispose()
