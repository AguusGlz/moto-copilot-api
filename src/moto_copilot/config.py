from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    llm_provider: Literal["claude", "fake"] = "fake"
    # `SecretStr` evita que la clave aparezca en registros o errores.
    anthropic_api_key: SecretStr | None = None
    chat_model: str = "claude-opus-5-6"
    chat_effort: Literal["low", "medium", "high", "xhigh", "max"] = "medium"
    scope_model: str = "claude-haiku-5-5"
