from collections.abc import AsyncGenerator

import anyio
from starlette.responses import StreamingResponse
from starlette.types import Receive, Scope, Send


class EventStreamResponse(StreamingResponse):
    """Server-Sent Events que cierra el generador pase lo que pase.

    Starlette deja de leerlo si el cliente se va, pero no lo cierra: el generador
    no se enteraría de que tiene que guardar lo que hizo. Recibe el primer evento
    aparte porque cerrar un generador que nunca empezó no ejecuta nada.
    """

    media_type = "text/event-stream"

    def __init__(self, first: str, rest: AsyncGenerator[str]) -> None:
        async def body() -> AsyncGenerator[str]:
            yield first
            async for event in rest:
                yield event

        # `X-Accel-Buffering` pide a los proxies que no junten los eventos.
        super().__init__(body(), headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
        self._rest = rest

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            with anyio.CancelScope(shield=True):
                await self._rest.aclose()
