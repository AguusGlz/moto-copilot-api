from typing import Literal

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    llm_provider: Literal["claude", "fake"] = "fake"
    # `SecretStr` evita que la clave aparezca en registros o errores.
    anthropic_api_key: SecretStr | None = None
    chat_model: str = "claude-opus-5-6"
    chat_effort: Literal["low", "medium", "high", "xhigh", "max"] = "medium"
    scope_model: str = "claude-haiku-5-5"

    @field_validator("database_url")
    @classmethod
    def use_asyncpg(cls, value: str) -> str:
        """Adapta la URL que entregan los proveedores, pensada para libpq.

        asyncpg usa otro nombre para `sslmode` y no conoce `channel_binding`.
        """
        if not value.startswith(("postgres://", "postgresql://")):
            return value
        url = make_url(value.replace("postgres://", "postgresql://", 1))
        query = dict(url.query)
        query.pop("channel_binding", None)
        if sslmode := query.pop("sslmode", None):
            query["ssl"] = sslmode
        return url.set(drivername="postgresql+asyncpg", query=query).render_as_string(
            hide_password=False
        )
