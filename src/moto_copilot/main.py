from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker

from moto_copilot.config import Settings
from moto_copilot.domains.chat import routes as chat_routes
from moto_copilot.shared.db.session import create_engine
from moto_copilot.shared.http import health
from moto_copilot.shared.http.errors import UnexpectedErrorMiddleware, register_error_handlers
from moto_copilot.shared.http.request_id import RequestIdMiddleware
from moto_copilot.shared.llm.factory import create_llm
from moto_copilot.shared.llm.port import LLM

PROMPTS = Path(__file__).parents[2] / "prompts"


def create_app(settings: Settings | None = None, llm: LLM | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = create_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await engine.dispose()

    app = FastAPI(title="Moto Copilot", lifespan=lifespan)
    app.state.settings = settings
    app.state.sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    app.state.llm = llm or create_llm(settings)
    app.state.chat_prompt = (PROMPTS / "chat.md").read_text(encoding="utf-8")

    register_error_handlers(app)
    # El último que se agrega queda afuera: primero se asigna el request_id.
    app.add_middleware(UnexpectedErrorMiddleware)
    app.add_middleware(RequestIdMiddleware)

    app.include_router(health.router)
    app.include_router(chat_routes.router)
    return app
