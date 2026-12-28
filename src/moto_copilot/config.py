from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    llm_provider: Literal["claude", "fake"] = "fake"
    chat_model: str = "claude-opus-5-6"
    chat_effort: str = "medium"
    scope_model: str = "claude-haiku-5-5"
