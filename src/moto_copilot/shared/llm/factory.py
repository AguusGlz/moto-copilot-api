from anthropic import AsyncAnthropic

from moto_copilot.config import Settings
from moto_copilot.shared.llm.claude import ClaudeLLM
from moto_copilot.shared.llm.fake import DEMO_CHUNKS, FakeLLM
from moto_copilot.shared.llm.port import LLM
from moto_copilot.shared.llm.pricing import PRICES

# Máximo sin recibir nada. Claude manda señales mientras razona.
TIMEOUT_SECONDS = 60


def create_llm(settings: Settings) -> LLM:
    if settings.llm_provider == "fake":
        return FakeLLM(DEMO_CHUNKS, delay=0.08)

    # Mejor no arrancar que descubrirlo con la primera respuesta.
    if settings.chat_model not in PRICES:
        raise ValueError(f"CHAT_MODEL sin precio cargado: {settings.chat_model}")
    if settings.anthropic_api_key is None or not settings.anthropic_api_key.get_secret_value():
        raise ValueError("LLM_PROVIDER=claude necesita ANTHROPIC_API_KEY")
    client = AsyncAnthropic(
        api_key=settings.anthropic_api_key.get_secret_value(), timeout=TIMEOUT_SECONDS
    )
    return ClaudeLLM(client, model=settings.chat_model, effort=settings.chat_effort)
