import pytest
from pydantic import SecretStr

from moto_copilot.config import Settings
from moto_copilot.shared.llm.claude import ClaudeLLM
from moto_copilot.shared.llm.factory import create_classifier, create_llm


def settings(**values: object) -> Settings:
    return Settings(_env_file=None, database_url="x", llm_provider="claude", **values)


def test_claude_uses_the_chat_model() -> None:
    llm = create_llm(settings(anthropic_api_key=SecretStr("test")))
    assert isinstance(llm, ClaudeLLM)
    assert llm.model == "claude-opus-5-6"


def test_claude_without_key_does_not_start(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
        create_llm(settings())


def test_model_without_price_does_not_start() -> None:
    with pytest.raises(ValueError, match="CHAT_MODEL"):
        create_llm(settings(anthropic_api_key=SecretStr("test"), chat_model="otro"))


def test_scope_check_uses_its_own_model() -> None:
    key = SecretStr("test")
    assert create_classifier(settings(anthropic_api_key=key)).model == "claude-haiku-5-5"
    with pytest.raises(ValueError, match="SCOPE_MODEL"):
        create_classifier(settings(anthropic_api_key=key, scope_model="otro"))
