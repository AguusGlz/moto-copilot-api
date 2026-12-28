import pytest

from moto_copilot.config import Settings


def test_defaults_do_not_call_claude(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    settings = Settings(_env_file=None, database_url="postgresql+asyncpg://localhost/x")
    assert settings.llm_provider == "fake"
    assert (settings.chat_model, settings.chat_effort) == ("claude-opus-5-6", "medium")
    assert settings.scope_model == "claude-haiku-5-5"
