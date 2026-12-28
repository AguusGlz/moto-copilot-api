from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker

from moto_copilot.config import Settings
from moto_copilot.domains.chat import routes as chat_routes
from moto_copilot.shared.db.session import create_engine
from moto_copilot.shared.http import health
from moto_copilot.shared.http.errors import UnexpectedErrorMiddleware, register_error_handlers
from moto_copilot.shared.http.request_id import RequestIdMiddleware


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = create_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await engine.dispose()

    app = FastAPI(title="Moto Copilot", lifespan=lifespan)
    app.state.settings = settings
    app.state.sessionmaker = async_sessionmaker(engine, expire_on_commit=False)

    register_error_handlers(app)
    # El último que se agrega queda afuera: primero se asigna el request_id.
    app.add_middleware(UnexpectedErrorMiddleware)
    app.add_middleware(RequestIdMiddleware)

    app.include_router(health.router)
    app.include_router(chat_routes.router)
    return app
