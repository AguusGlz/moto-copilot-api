"""Errores con el formato Problem Details (RFC 9457)."""

import logging
from collections.abc import Mapping
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from moto_copilot.shared.http.request_id import get_request_id

logger = logging.getLogger(__name__)

HTTP_TITLES = {
    404: "Recurso no encontrado",
    405: "Método no permitido",
}


class AppError(Exception):
    """Base de todos los errores propios."""

    def __init__(self, code: str, title: str, status: int) -> None:
        super().__init__(title)
        self.code = code
        self.title = title
        self.status = status


class StorageUnavailable(AppError):
    def __init__(self) -> None:
        super().__init__("STORAGE_UNAVAILABLE", "Base de datos no disponible", 503)


def problem_response(
    request: Request,
    *,
    code: str,
    title: str,
    status: int,
    headers: Mapping[str, str] | None = None,
    **extra: Any,
) -> JSONResponse:
    return JSONResponse(
        {
            "type": f"/errors/{code.lower().replace('_', '-')}",
            "title": title,
            "status": status,
            "code": code,
            "request_id": get_request_id(request),
            **extra,
        },
        status_code=status,
        headers=headers,
        media_type="application/problem+json",
    )


async def handle_app_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)  # noqa: S101
    return problem_response(request, code=exc.code, title=exc.title, status=exc.status)


async def handle_http_exception(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, HTTPException)  # noqa: S101
    return problem_response(
        request,
        code=HTTPStatus(exc.status_code).name,
        title=HTTP_TITLES.get(exc.status_code, "No se pudo completar el pedido"),
        status=exc.status_code,
        headers=exc.headers,
    )


async def handle_validation_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)  # noqa: S101
    # El primer elemento de `loc` es el origen (body, path, query). No se
    # devuelve el valor recibido, que puede tener datos del usuario.
    errors = [
        {"field": ".".join(str(part) for part in e["loc"][1:]), "message": e["msg"]}
        for e in exc.errors()
    ]
    return problem_response(
        request, code="VALIDATION_ERROR", title="Datos inválidos", status=422, errors=errors
    )


class UnexpectedErrorMiddleware:
    """Convierte un error no previsto en un 500 sin detalles internos.

    Va dentro de `RequestIdMiddleware`. Un handler de `Exception` no alcanza:
    Starlette lo ejecuta por fuera de los middlewares y perdería el encabezado.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        started = False

        async def track_start(message: Message) -> None:
            nonlocal started
            started = started or message["type"] == "http.response.start"
            await send(message)

        try:
            await self.app(scope, receive, track_start)
        except Exception:
            request = Request(scope)
            logger.exception("Error inesperado, request_id=%s", get_request_id(request))
            if started:
                # Ya no se puede cambiar el estado: el servidor corta la conexión.
                raise
            response = problem_response(
                request, code="INTERNAL_ERROR", title="Ocurrió un error inesperado", status=500
            )
            await response(scope, receive, send)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, handle_app_error)
    app.add_exception_handler(HTTPException, handle_http_exception)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
