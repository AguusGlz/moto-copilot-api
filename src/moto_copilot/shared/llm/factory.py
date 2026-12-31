from anthropic import AsyncAnthropic

from moto_copilot.config import Settings
from moto_copilot.shared.llm.claude import ClaudeClassifier, ClaudeLLM
from moto_copilot.shared.llm.fake import DEMO_CHUNKS, FakeLLM
from moto_copilot.shared.llm.port import LLM
from moto_copilot.shared.llm.pricing import PRICES

# Máximo sin recibir nada. Claude manda señales mientras razona.
TIMEOUT_SECONDS = 60


def create_llm(settings: Settings) -> LLM:
    if settings.llm_provider == "fake":
        return FakeLLM(DEMO_CHUNKS, delay=0.08)
    require_price("CHAT_MODEL", settings.chat_model)
    return ClaudeLLM(
        create_client(settings), model=settings.chat_model, effort=settings.chat_effort
    )


def create_classifier(settings: Settings) -> ClaudeClassifier:
    require_price("SCOPE_MODEL", settings.scope_model)
    return ClaudeClassifier(create_client(settings), model=settings.scope_model)


# Las dos comprobaciones corren al arrancar: mejor eso que descubrirlo con la
# primera respuesta.
def require_price(variable: str, model: str) -> None:
    if model not in PRICES:
        raise ValueError(f"{variable} sin precio cargado: {model}")


def create_client(settings: Settings) -> AsyncAnthropic:
    if settings.anthropic_api_key is None or not settings.anthropic_api_key.get_secret_value():
        raise ValueError("LLM_PROVIDER=claude necesita ANTHROPIC_API_KEY")
    return AsyncAnthropic(
        api_key=settings.anthropic_api_key.get_secret_value(), timeout=TIMEOUT_SECONDS
    )
