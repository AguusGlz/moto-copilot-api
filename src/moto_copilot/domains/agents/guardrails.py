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
    "Solo puedo ayudarte con motos: comparar, elegir, fichas técnicas y mantenimiento."
)
NEARBY_REPLY = (
    "Ese tema todavía no lo cubro. Por ahora puedo comparar motos, ayudarte a elegir "
    "y resolver dudas de mantenimiento."
)
FIXED_REPLIES: dict[Scope, str] = {"off_topic": OFF_TOPIC_REPLY, "nearby": NEARBY_REPLY}

MIXED_INSTRUCTION = (
    "El último mensaje mezcla motos con otro tema. Respondé solo la parte de motos y "
    "aclará en una frase que con lo demás no podés ayudar."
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
            logger.warning("Falló el control de tema: %s", type(exc).__name__)
            raise ScopeCheckUnavailable from exc
        for scope in SCOPES:
            if scope == result.label:
                return ScopeCheck(scope, result.usage)
        logger.warning("El control de tema devolvió una categoría desconocida")
        raise ScopeCheckUnavailable


def as_data(message: str, history: Sequence[ChatTurn]) -> str:
    """El texto ajeno viaja como JSON y sin `<`, así no puede cerrar la etiqueta."""
    data = {
        "historial": [
            {"rol": "usuario" if turn.role == "user" else "chat", "texto": turn.content}
            for turn in history[-HISTORY_LIMIT:]
        ],
        "mensaje": message,
    }
    encoded = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return f"<datos>\n{encoded}\n</datos>\n\nClasificá el campo `mensaje`."


def demo_scope(content: str) -> str:
    """Para probar la pantalla sin costo: rechaza recetas y acepta lo demás."""
    data = json.loads(content.split("\n")[1])
    return "off_topic" if re.search(r"receta|huevo", data["mensaje"], re.I) else "in_scope"
