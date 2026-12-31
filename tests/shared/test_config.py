import pytest

from moto_copilot.config import Settings


def test_defaults_do_not_call_claude(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    settings = Settings(_env_file=None, database_url="postgresql+asyncpg://localhost/x")
    assert settings.llm_provider == "fake"
    assert (settings.chat_model, settings.chat_effort) == ("claude-opus-5-6", "medium")
    assert settings.scope_model == "claude-haiku-5-5"


@pytest.mark.parametrize("scheme", ["postgres", "postgresql"])
def test_adapts_the_url_of_a_hosted_database(scheme: str) -> None:
    url = f"{scheme}://u:p%40ss@db-host/x?sslmode=require&channel_binding=require"
    settings = Settings(_env_file=None, database_url=url)
    assert settings.database_url == "postgresql+asyncpg://u:p%40ss@db-host/x?ssl=require"


def test_keeps_a_url_that_already_names_the_driver() -> None:
    url = "postgresql+asyncpg://moto:moto@127.0.0.1:5432/x"
    assert Settings(_env_file=None, database_url=url).database_url == url
