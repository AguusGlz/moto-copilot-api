import asyncio
import json
from collections.abc import AsyncIterator
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
import uvicorn
from fastapi import FastAPI
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from moto_copilot.domains.agents.guardrails import (
    MIXED_INSTRUCTION,
    NEARBY_REPLY,
    OFF_TOPIC_REPLY,
)
from moto_copilot.domains.chat.models import LOCAL_USER_ID, Run
from moto_copilot.domains.chat.repository import ChatRepository
from moto_copilot.shared.llm.fake import FakeClassifier, FakeLLM
from moto_copilot.shared.llm.port import ChatTurn, LLMUnavailable

Sessionmaker = async_sessionmaker[AsyncSession]


def parse(body: str) -> list[tuple[str, dict[str, Any]]]:
    events = []
    for block in body.strip().split("\n\n"):
        name, data = block.split("\n")
        events.append((name.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return events


def names(body: str) -> list[str]:
    return [name for name, _ in parse(body)]


def payload(content: str = "Which motorcycle suits me?", **values: object) -> dict[str, object]:
    return {"client_message_id": str(uuid4()), "agent": "auto", "content": content, **values}


async def history(client: httpx.AsyncClient, url: str) -> list[tuple[str, str, str]]:
    r = await client.get(url)
    return [(m["role"], m["content"], m["status"]) for m in r.json()]


async def last_run(sessionmaker: Sessionmaker) -> Run:
    async with sessionmaker() as session:
        run = await session.scalar(select(Run).order_by(Run.started_at.desc()).limit(1))
    assert run is not None
    return run


async def wait_for_run(sessionmaker: Sessionmaker, status: str) -> None:
    async with asyncio.timeout(5):
        while (await last_run(sessionmaker)).status != status:
            await asyncio.sleep(0.01)


@pytest.fixture
async def url(sessionmaker: Sessionmaker) -> str:
    async with sessionmaker.begin() as session:
        conversation = await ChatRepository(session).create_conversation(LOCAL_USER_ID)
    return f"/v1/conversations/{conversation.id}/messages"


@pytest.fixture
async def live_client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    """Client against a real server: the simulated one bunches up the whole answer."""
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning"))
    task = asyncio.create_task(server.serve())
    while not server.started:
        await asyncio.sleep(0.01)
    port = server.servers[0].sockets[0].getsockname()[1]
    async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{port}") as client:
        yield client
    server.should_exit = True
    await task


@pytest.mark.parametrize("content", ["", "  \n ", "a" * 4001, "a\x00b"])
async def test_rejects_invalid_content(client: httpx.AsyncClient, url: str, content: str) -> None:
    r = await client.post(url, json=payload(content))
    assert (r.status_code, r.json()["code"]) == (422, "VALIDATION_ERROR")


async def test_accepts_the_longest_content(client: httpx.AsyncClient, url: str) -> None:
    assert (await client.post(url, json=payload("a" * 4000))).status_code == 200


async def test_rejects_other_agents(client: httpx.AsyncClient, url: str) -> None:
    r = await client.post(url, json=payload(agent="mechanic"))
    assert (r.status_code, r.json()["code"]) == (422, "AGENT_NOT_AVAILABLE")


async def test_missing_conversation(client: httpx.AsyncClient, url: str) -> None:
    r = await client.post(f"/v1/conversations/{uuid4()}/messages", json=payload())
    assert (r.status_code, r.json()["code"]) == (404, "CONVERSATION_NOT_FOUND")


async def test_answers_and_saves(
    client: httpx.AsyncClient, url: str, sessionmaker: Sessionmaker
) -> None:
    question = "Which motorcycle suits me for riding on the highway every single weekend?"
    r = await client.post(url, json=payload(question))

    assert r.headers["content-type"].startswith("text/event-stream")
    events = parse(r.text)
    assert [name for name, _ in events] == [
        "run.started",
        "message.delta",
        "message.delta",
        "message.delta",
        "message.completed",
    ]
    saved = (await client.get(url)).json()
    assert events[-1][1] == {
        "message_id": saved[1]["id"],
        "outcome": "answered",
        "sources": [],
    }
    assert await history(client, url) == [
        ("user", question, "complete"),
        ("assistant", "It depends on use.", "complete"),
    ]
    run = await last_run(sessionmaker)
    assert run.id == UUID(events[0][1]["run_id"])
    assert (run.status, run.input_tokens, run.output_tokens) == ("completed", 15, 4)
    assert run.cost_usd == Decimal("0")
    conversations = (await client.get("/v1/conversations")).json()
    assert conversations[0]["title"] == question[:60]


async def test_only_the_first_message_sets_the_title(client: httpx.AsyncClient, url: str) -> None:
    await client.post(url, json=payload("First"))
    await client.post(url, json=payload("Second"))
    assert (await client.get("/v1/conversations")).json()[0]["title"] == "First"


async def test_repeated_message_returns_the_saved_answer(
    client: httpx.AsyncClient, url: str, llm: FakeLLM
) -> None:
    body = payload()
    first = parse((await client.post(url, json=body)).text)
    second = parse((await client.post(url, json=body)).text)

    assert second == [first[0], ("message.delta", {"text": "It depends on use."}), first[-1]]
    assert len(llm.calls) == 1
    assert len(await history(client, url)) == 2


async def test_failure_while_answering(
    client: httpx.AsyncClient, url: str, llm: FakeLLM, sessionmaker: Sessionmaker
) -> None:
    llm.fail_after = 1
    body = payload("Hello")
    r = await client.post(url, json=body)

    assert parse(r.text)[-1] == (
        "run.failed",
        {"code": "LLM_UNAVAILABLE", "request_id": r.headers["X-Request-ID"]},
    )
    assert await history(client, url) == [("user", "Hello", "complete")]
    run = await last_run(sessionmaker)
    assert (run.status, run.error_code) == ("failed", "LLM_UNAVAILABLE")

    # Retrying the same message answers it without duplicating it.
    llm.fail_after = None
    assert names((await client.post(url, json=body)).text)[-1] == "message.completed"
    assert [role for role, _, _ in await history(client, url)] == ["user", "assistant"]


async def test_unexpected_failure_hides_the_details(
    client: httpx.AsyncClient, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*_: object) -> Decimal:
        raise RuntimeError("secret")

    monkeypatch.setattr("moto_copilot.domains.chat.service.cost_usd", broken)
    r = await client.post(url, json=payload())
    name, data = parse(r.text)[-1]
    assert (name, data["code"]) == ("run.failed", "INTERNAL_ERROR")
    assert "secret" not in r.text


async def test_empty_answer_is_a_failure(client: httpx.AsyncClient, url: str, llm: FakeLLM) -> None:
    llm.chunks = []
    r = await client.post(url, json=payload())
    assert parse(r.text)[-1][1]["code"] == "LLM_UNAVAILABLE"


async def test_slow_answer_is_cut(
    client: httpx.AsyncClient, url: str, llm: FakeLLM, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("moto_copilot.domains.chat.service.ANSWER_TIMEOUT_SECONDS", 0.05)
    llm.delay = 10
    r = await client.post(url, json=payload())
    assert parse(r.text)[-1][1]["code"] == "LLM_UNAVAILABLE"


async def test_abandoned_run_does_not_block(
    client: httpx.AsyncClient, url: str, sessionmaker: Sessionmaker
) -> None:
    conversation_id = UUID(url.split("/")[3])
    async with sessionmaker.begin() as session:
        run = await ChatRepository(session).start_run(conversation_id, "fake")
    r = await client.post(url, json=payload())
    assert (r.status_code, r.json()["code"]) == (409, "RUN_IN_PROGRESS")

    async with sessionmaker.begin() as session:
        await session.execute(text("UPDATE runs SET started_at = now() - interval '6 minutes'"))
    assert names((await client.post(url, json=payload())).text)[-1] == "message.completed"
    async with sessionmaker() as session:
        abandoned = await session.get_one(Run, run.id)
    assert (abandoned.status, abandoned.error_code) == ("failed", "RUN_ABANDONED")


async def test_model_gets_the_last_messages(
    client: httpx.AsyncClient, url: str, llm: FakeLLM, sessionmaker: Sessionmaker
) -> None:
    conversation_id = UUID(url.split("/")[3])
    async with sessionmaker.begin() as session:
        repository = ChatRepository(session)
        for i in range(1, 31):
            await repository.add_message(conversation_id, "user" if i % 2 else "assistant", f"m{i}")
    await client.post(url, json=payload("new"))
    turns = llm.calls[0]
    assert [t.content for t in turns] == [f"m{i}" for i in range(11, 31)] + ["new"]
    assert turns[0] == ChatTurn("user", "m11")


async def test_history_never_starts_with_the_assistant(
    client: httpx.AsyncClient, url: str, llm: FakeLLM, sessionmaker: Sessionmaker
) -> None:
    conversation_id = UUID(url.split("/")[3])
    async with sessionmaker.begin() as session:
        repository = ChatRepository(session)
        for i in range(1, 30):
            await repository.add_message(conversation_id, "user" if i % 2 else "assistant", f"m{i}")
    await client.post(url, json=payload("new"))
    assert llm.calls[0][0] == ChatTurn("user", "m11")


async def test_only_one_answer_at_a_time(
    live_client: httpx.AsyncClient, url: str, llm: FakeLLM
) -> None:
    llm.delay = 0.2
    async with live_client.stream("POST", url, json=payload()) as first:
        second = await live_client.post(url, json=payload())
        assert (second.status_code, second.json()["code"]) == (409, "RUN_IN_PROGRESS")
        await first.aread()
    assert len(await history(live_client, url)) == 2


async def test_disconnection_keeps_what_was_written(
    live_client: httpx.AsyncClient, url: str, llm: FakeLLM, sessionmaker: Sessionmaker
) -> None:
    # With this delay, the third chunk does not arrive before the cut.
    llm.chunks = ["One ", "two ", "three"]
    llm.delay = 0.3
    body = payload("Hello")
    received = ""
    async with live_client.stream("POST", url, json=body) as stream:
        async for chunk in stream.aiter_text():
            received += chunk
            if received.count("message.delta") == 2:
                break
    await wait_for_run(sessionmaker, "stopped")
    assert await history(live_client, url) == [
        ("user", "Hello", "complete"),
        ("assistant", "One two ", "stopped"),
    ]

    llm.delay = 0
    # Retrying the same message replaces the cut answer.
    r = await live_client.post(url, json=body)
    assert names(r.text)[-1] == "message.completed"
    assert await history(live_client, url) == [
        ("user", "Hello", "complete"),
        ("assistant", "One two three", "complete"),
    ]


async def test_disconnection_before_any_text(
    live_client: httpx.AsyncClient, url: str, llm: FakeLLM, sessionmaker: Sessionmaker
) -> None:
    llm.delay = 60
    body = payload("Hello")
    async with live_client.stream("POST", url, json=body):
        pass
    await wait_for_run(sessionmaker, "stopped")
    assert await history(live_client, url) == [("user", "Hello", "complete")]

    llm.delay = 0
    assert names((await live_client.post(url, json=payload("Another"))).text)[-1] == (
        "message.completed"
    )
    # The conversation moved on: an old message is not answered out of order.
    r = await live_client.post(url, json=body)
    assert (r.status_code, r.json()["code"]) == (409, "MESSAGE_SUPERSEDED")


async def test_stop_works_without_closing_the_connection(
    live_client: httpx.AsyncClient, url: str, llm: FakeLLM
) -> None:
    """A proxy can keep the connection open even after the user has left."""
    llm.chunks = ["One ", *["more "] * 100]
    llm.delay = 0.1
    body = payload("Hello")
    async with live_client.stream("POST", url, json=body) as stream:
        lines = stream.aiter_lines()
        async for line in lines:
            if line == "event: message.delta":
                break
        r = await live_client.post(
            f"{url}/stop", json={"client_message_id": body["client_message_id"]}
        )
        assert r.status_code == 204
        # When it returns, the answer is saved and the chat can go on.
        _, answer = await history(live_client, url)
        assert answer[1].startswith("One ")
        assert answer[2] == "stopped"
        rest = [line async for line in lines]
    assert "event: message.completed" not in rest
    assert "event: run.failed" not in rest

    llm.chunks, llm.delay = ["Done"], 0
    r = await live_client.post(url, json=payload("Another"))
    assert names(r.text)[-1] == "message.completed"


async def test_stop_before_any_text(
    live_client: httpx.AsyncClient, url: str, llm: FakeLLM, sessionmaker: Sessionmaker
) -> None:
    llm.delay = 60
    body = payload("Hello")
    async with live_client.stream("POST", url, json=body) as stream:
        await live_client.post(f"{url}/stop", json={"client_message_id": body["client_message_id"]})
        assert (await last_run(sessionmaker)).status == "stopped"
        await stream.aread()
    assert await history(live_client, url) == [("user", "Hello", "complete")]


async def test_stop_that_arrives_before_the_message(
    client: httpx.AsyncClient, url: str, llm: FakeLLM, sessionmaker: Sessionmaker
) -> None:
    llm.delay = 60
    body = payload("Hello")
    stop = asyncio.create_task(
        client.post(f"{url}/stop", json={"client_message_id": body["client_message_id"]})
    )
    await asyncio.sleep(0.2)
    await client.post(url, json=body)
    assert (await stop).status_code == 204
    assert (await last_run(sessionmaker)).status == "stopped"


async def test_stop_after_the_answer_changes_nothing(client: httpx.AsyncClient, url: str) -> None:
    body = payload("Hello")
    await client.post(url, json=body)
    r = await client.post(f"{url}/stop", json={"client_message_id": body["client_message_id"]})
    assert r.status_code == 204
    assert (await history(client, url))[1] == ("assistant", "It depends on use.", "complete")


async def test_stop_in_a_missing_conversation(client: httpx.AsyncClient, url: str) -> None:
    r = await client.post(
        f"/v1/conversations/{uuid4()}/messages/stop", json={"client_message_id": str(uuid4())}
    )
    assert (r.status_code, r.json()["code"]) == (404, "CONVERSATION_NOT_FOUND")


async def test_stop_does_not_touch_a_later_answer(
    client: httpx.AsyncClient, url: str, sessionmaker: Sessionmaker
) -> None:
    old = payload("Old")
    await client.post(url, json=old)
    await client.post(url, json=payload("New"))
    conversation_id = UUID(url.split("/")[3])
    async with sessionmaker.begin() as session:
        run = await ChatRepository(session).start_run(conversation_id, "fake")
    await client.post(f"{url}/stop", json={"client_message_id": old["client_message_id"]})
    async with sessionmaker() as session:
        assert (await session.get_one(Run, run.id)).stop_requested_at is None


@pytest.mark.parametrize("scope", ["in_scope", "small_talk"])
async def test_allowed_topics_reach_the_model(
    client: httpx.AsyncClient, url: str, llm: FakeLLM, classifier: FakeClassifier, scope: str
) -> None:
    classifier.decide = lambda _: scope
    r = await client.post(url, json=payload())
    assert parse(r.text)[-1][1]["outcome"] == "answered"
    assert MIXED_INSTRUCTION not in llm.systems[0]


async def test_mixed_question_limits_the_answer(
    client: httpx.AsyncClient, url: str, llm: FakeLLM, classifier: FakeClassifier
) -> None:
    classifier.decide = lambda _: "mixed"
    r = await client.post(url, json=payload("Compare these two and tell me a joke"))
    assert parse(r.text)[-1][1]["outcome"] == "answered"
    assert MIXED_INSTRUCTION in llm.systems[0]
    assert "joke" not in llm.systems[0]


@pytest.mark.parametrize(
    ("scope", "reply"), [("off_topic", OFF_TOPIC_REPLY), ("nearby", NEARBY_REPLY)]
)
async def test_other_topics_get_a_fixed_reply(
    client: httpx.AsyncClient,
    url: str,
    llm: FakeLLM,
    classifier: FakeClassifier,
    sessionmaker: Sessionmaker,
    scope: str,
    reply: str,
) -> None:
    classifier.decide = lambda _: scope
    body = payload("Give me a fried egg recipe")
    events = parse((await client.post(url, json=body)).text)

    assert [name for name, _ in events] == ["run.started", "message.delta", "message.completed"]
    assert events[1][1] == {"text": reply}
    assert events[2][1]["outcome"] == "off_topic"
    assert llm.calls == []
    assert (await history(client, url))[1] == ("assistant", reply, "off_topic")
    run = await last_run(sessionmaker)
    # The check is charged too, even if there was no answer.
    assert (run.status, run.input_tokens, run.output_tokens) == ("blocked", 5, 1)

    # When repeated, it is still marked as off topic.
    assert parse((await client.post(url, json=body)).text)[-1][1]["outcome"] == "off_topic"
    assert len(classifier.calls) == 1


async def test_without_scope_check_there_is_no_answer(
    client: httpx.AsyncClient,
    url: str,
    llm: FakeLLM,
    classifier: FakeClassifier,
    sessionmaker: Sessionmaker,
) -> None:
    classifier.error = LLMUnavailable()
    body = payload()
    r = await client.post(url, json=body)
    assert parse(r.text)[-1][0] == "run.failed"
    assert parse(r.text)[-1][1]["code"] == "SCOPE_CHECK_UNAVAILABLE"
    assert llm.calls == []
    assert (await last_run(sessionmaker)).error_code == "SCOPE_CHECK_UNAVAILABLE"

    classifier.error = None
    assert names((await client.post(url, json=body)).text)[-1] == "message.completed"


async def test_failed_answer_still_records_the_scope_check(
    client: httpx.AsyncClient, url: str, llm: FakeLLM, sessionmaker: Sessionmaker
) -> None:
    llm.fail_after = 0
    await client.post(url, json=payload())
    run = await last_run(sessionmaker)
    assert (run.status, run.input_tokens) == ("failed", 5)
