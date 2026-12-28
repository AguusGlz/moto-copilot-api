import logging

import httpx
import pytest


async def test_health_ok(client: httpx.AsyncClient) -> None:
    r = await client.get("/health")
    assert (r.status_code, r.json()) == (200, {"status": "ok", "database": "ok"})


async def test_health_reports_database_down(client_without_db: httpx.AsyncClient) -> None:
    r = await client_without_db.get("/health")
    assert (r.status_code, r.json()["code"]) == (503, "STORAGE_UNAVAILABLE")


async def test_unknown_route_uses_problem_details(client_without_db: httpx.AsyncClient) -> None:
    r = await client_without_db.get("/nope")
    assert r.status_code == 404
    assert r.headers["content-type"] == "application/problem+json"
    body = r.json()
    assert body["request_id"] == r.headers["x-request-id"]
    assert (body["type"], body["code"]) == ("/errors/not-found", "NOT_FOUND")


async def test_wrong_method_keeps_allow_header(client_without_db: httpx.AsyncClient) -> None:
    r = await client_without_db.post("/health")
    assert (r.status_code, r.json()["code"]) == (405, "METHOD_NOT_ALLOWED")
    assert r.headers["allow"] == "GET"


async def test_unexpected_error_hides_details(
    client_with_broken_route: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.ERROR):
        r = await client_with_broken_route.get("/boom")
    assert r.status_code == 500
    assert r.json()["code"] == "INTERNAL_ERROR" and "secret" not in r.text
    # El detalle queda en el registro, y se encuentra con el request_id.
    assert r.json()["request_id"] == r.headers["x-request-id"]
    assert r.headers["x-request-id"] in caplog.text and "secret" in caplog.text


async def test_validation_error_names_the_field(
    client_with_broken_route: httpx.AsyncClient,
) -> None:
    r = await client_with_broken_route.get("/items/abc")
    assert (r.status_code, r.json()["code"]) == (422, "VALIDATION_ERROR")
    assert [e["field"] for e in r.json()["errors"]] == ["item_id"]


async def test_request_id_ignores_the_client_value(client_without_db: httpx.AsyncClient) -> None:
    r = await client_without_db.get("/nope", headers={"X-Request-ID": "elegido-por-el-cliente"})
    assert r.headers.get_list("x-request-id")[0].startswith("req_")
