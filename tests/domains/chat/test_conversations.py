from uuid import uuid4

import httpx
from fastapi import FastAPI

from moto_copilot.domains.chat.routes import current_user_id


async def create(client: httpx.AsyncClient) -> str:
    r = await client.post("/v1/conversations")
    assert r.status_code == 201
    conversation_id: str = r.json()["id"]
    return conversation_id


async def test_create_uses_default_title(client: httpx.AsyncClient) -> None:
    r = await client.post("/v1/conversations")
    assert (r.status_code, r.json()["title"]) == (201, "Nueva conversación")


async def test_list_starts_with_the_most_recent(client: httpx.AsyncClient) -> None:
    first, second = await create(client), await create(client)
    r = await client.get("/v1/conversations")
    assert [c["id"] for c in r.json()] == [second, first]


async def test_new_conversation_has_no_messages(client: httpx.AsyncClient) -> None:
    r = await client.get(f"/v1/conversations/{await create(client)}/messages")
    assert (r.status_code, r.json()) == (200, [])


async def test_missing_conversation_returns_404(client: httpx.AsyncClient) -> None:
    r = await client.get(f"/v1/conversations/{uuid4()}/messages")
    assert (r.status_code, r.json()["code"]) == (404, "CONVERSATION_NOT_FOUND")


async def test_other_users_conversation_looks_missing(
    app: FastAPI, client: httpx.AsyncClient
) -> None:
    conversation_id = await create(client)
    app.dependency_overrides[current_user_id] = uuid4
    r = await client.get(f"/v1/conversations/{conversation_id}/messages")
    assert (r.status_code, r.json()["code"]) == (404, "CONVERSATION_NOT_FOUND")
    assert (await client.get("/v1/conversations")).json() == []
