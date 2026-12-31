"""Control de tema: qué mensajes responde el asistente."""

import asyncio
import json
import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, get_args

from moto_copilot.domains.agents.errors import ScopeCheckUnavailable
from moto_copilot.shared.http.errors import AppError
from moto_copilot.shared.llm.port import ChatTurn, Classifier, Completed

logger = logging.getLogger(__name__)

Scope = Literal["in_scope", "small_talk", "nearby", "mixed", "off_topic"]
SCOPES: tuple[Scope, ...] = get_args(Scope)

# Los textos fijos los escribimos nosotros, no el modelo.
OFF_TOPIC_REPLY = (
    "I can only help with motorcycles: comparing, choosing, spec sheets and maintenance."
)
NEARBY_REPLY = (
    "I don't cover that topic yet. For now I can compare motorcycles, help you choose one "
    "and answer maintenance questions."
)
FIXED_REPLIES: dict[Scope, str] = {"off_topic": OFF_TOPIC_REPLY, "nearby": NEARBY_REPLY}

MIXED_INSTRUCTION = (
    "The last message mixes motorcycles with another topic. Answer only the motorcycle part "
    "and say in one sentence that you can't help with the rest."
)

HISTORY_LIMIT = 6
TIMEOUT_SECONDS = 15


@dataclass(frozen=True)
class ScopeCheck:
    scope: Scope
    usage: Completed


class ScopeGuard:
    def __init__(self, classifier: Classifier, prompt: str) -> None:
        self._classifier = classifier
        self._prompt = prompt

    @property
    def model(self) -> str:
        return self._classifier.model

    async def check(self, message: str, history: Sequence[ChatTurn]) -> ScopeCheck:
        """Ante cualquier falla lanza `ScopeCheckUnavailable`: sin control no se responde."""
        try:
            async with asyncio.timeout(TIMEOUT_SECONDS):
                result = await self._classifier.classify(
                    system=self._prompt, content=as_data(message, history), labels=SCOPES
                )
        except (TimeoutError, AppError) as exc:
            logger.warning("The topic check failed: %s", type(exc).__name__)
            raise ScopeCheckUnavailable from exc
        for scope in SCOPES:
            if scope == result.label:
                return ScopeCheck(scope, result.usage)
        logger.warning("The topic check returned an unknown category")
        raise ScopeCheckUnavailable


def as_data(message: str, history: Sequence[ChatTurn]) -> str:
    """El texto ajeno viaja como JSON y sin `<`, así no puede cerrar la etiqueta."""
    data = {
        "history": [
            {"role": "user" if turn.role == "user" else "chat", "text": turn.content}
            for turn in history[-HISTORY_LIMIT:]
        ],
        "message": message,
    }
    encoded = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return f"<data>\n{encoded}\n</data>\n\nClassify the `message` field."


def demo_scope(content: str) -> str:
    """Para probar la pantalla sin costo: rechaza recetas y acepta lo demás."""
    data = json.loads(content.split("\n")[1])
    return "off_topic" if re.search(r"recipe|\begg", data["message"], re.I) else "in_scope"
