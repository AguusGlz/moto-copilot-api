"""El adaptador con el SDK real y las respuestas HTTP simuladas."""

import json
from collections.abc import AsyncIterator, Callable

import httpx2
import pytest
from anthropic import AsyncAnthropic, DefaultAsyncHttpxClient

from moto_copilot.shared.llm.claude import ClaudeClassifier, ClaudeLLM
from moto_copilot.shared.llm.port import (
    ChatTurn,
    Classified,
    Completed,
    LLMRefused,
    LLMUnavailable,
    TextDelta,
)

Handler = Callable[[httpx2.Request], httpx2.Response]


def sse(*events: dict[str, object]) -> bytes:
    return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode()


START = sse(
    {
        "type": "message_start",
        "message": {
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": "claude-opus-5-6",
            "content": [],
            "stop_reason": None,
            "stop_sequence": None,
            "usage": {"input_tokens": 12, "output_tokens": 1},
        },
    },
    {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
)


def text(value: str) -> bytes:
    return sse(
        {
            "type": "content_block_delta",
            "index": 0,
            "delta": {"type": "text_delta", "text": value},
        }
    )


def end(stop_reason: str) -> bytes:
    return sse(
        {"type": "content_block_stop", "index": 0},
        {
            "type": "message_delta",
            "delta": {"stop_reason": stop_reason, "stop_sequence": None},
            "usage": {"output_tokens": 7},
        },
        {"type": "message_stop"},
    )


def streamed(content: bytes | AsyncIterator[bytes]) -> httpx2.Response:
    return httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=content)


async def ask(handler: Handler) -> list[TextDelta | Completed]:
    http_client = DefaultAsyncHttpxClient(transport=httpx2.MockTransport(handler))
    async with AsyncAnthropic(api_key="test", max_retries=0, http_client=http_client) as client:
        llm = ClaudeLLM(client, model="claude-opus-5-6", effort="medium")
        return [e async for e in llm.stream(system="Rules", turns=[ChatTurn("user", "Hello")])]


async def test_yields_text_in_order_and_then_usage() -> None:
    events = await ask(lambda _: streamed(START + text("Ho") + text("la") + end("end_turn")))
    assert events == [TextDelta("Ho"), TextDelta("la"), Completed("claude-opus-5-6", 12, 7)]


async def test_request_sets_effort_and_no_temperature() -> None:
    bodies = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        bodies.append(json.loads(request.content))
        return streamed(START + text("Hello") + end("end_turn"))

    await ask(handler)
    body = bodies[0]
    assert body["output_config"] == {"effort": "medium"}
    assert "temperature" not in body
    assert body["system"] == "Rules"
    assert body["messages"] == [{"role": "user", "content": "Hello"}]


async def test_refusal() -> None:
    with pytest.raises(LLMRefused):
        await ask(lambda _: streamed(START + end("refusal")))


async def test_overloaded_is_unavailable() -> None:
    error = {"type": "error", "error": {"type": "overloaded_error", "message": "x"}}
    with pytest.raises(LLMUnavailable):
        await ask(lambda _: httpx2.Response(529, json=error))


async def test_timeout_is_unavailable() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ReadTimeout("x", request=request)

    with pytest.raises(LLMUnavailable):
        await ask(handler)


async def test_connection_lost_while_answering_is_unavailable() -> None:
    async def body() -> AsyncIterator[bytes]:
        yield START + text("Ho")
        raise httpx2.ReadError("x")

    with pytest.raises(LLMUnavailable):
        await ask(lambda _: streamed(body()))


async def test_answer_without_ending_is_unavailable() -> None:
    with pytest.raises(LLMUnavailable):
        await ask(lambda _: streamed(START + text("Ho")))


def reply(text: str, stop_reason: str = "end_turn") -> httpx2.Response:
    return httpx2.Response(
        200,
        json={
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": "claude-haiku-5-5",
            "content": [
                {"type": "thinking", "thinking": "", "signature": "x"},
                {"type": "text", "text": text},
            ],
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": 12, "output_tokens": 7},
        },
    )


async def classify(handler: Handler) -> Classified:
    http_client = DefaultAsyncHttpxClient(transport=httpx2.MockTransport(handler))
    async with AsyncAnthropic(api_key="test", max_retries=0, http_client=http_client) as client:
        classifier = ClaudeClassifier(client, model="claude-haiku-5-5")
        return await classifier.classify(system="Rules", content="Hello", labels=["yes", "no"])


async def test_classifies_with_a_structured_answer() -> None:
    bodies = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        bodies.append(json.loads(request.content))
        return reply('{"label": "yes"}')

    assert await classify(handler) == Classified("yes", Completed("claude-haiku-5-5", 12, 7))
    schema = bodies[0]["output_config"]["format"]["schema"]
    assert schema["properties"]["label"]["enum"] == ["yes", "no"]
    assert bodies[0]["messages"] == [{"role": "user", "content": "Hello"}]
    assert "temperature" not in bodies[0]


@pytest.mark.parametrize(
    ("text", "stop_reason"),
    [
        ("", "end_turn"),
        ('{"label": "other"}', "end_turn"),
        ("[]", "end_turn"),
        ('{"label": "yes"}', "schema_enforcement_failed"),
        ('{"label": "y', "max_tokens"),
    ],
)
async def test_invalid_classification_is_unavailable(text: str, stop_reason: str) -> None:
    with pytest.raises(LLMUnavailable):
        await classify(lambda _: reply(text, stop_reason))


async def test_refused_classification() -> None:
    with pytest.raises(LLMRefused):
        await classify(lambda _: reply("", "refusal"))
