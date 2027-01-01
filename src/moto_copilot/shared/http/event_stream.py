from collections.abc import AsyncGenerator

import anyio
from starlette.responses import StreamingResponse
from starlette.types import Receive, Scope, Send


class EventStreamResponse(StreamingResponse):
    """Server-Sent Events that close the generator no matter what.

    Starlette stops reading it if the client leaves, but does not close it: the
    generator would never know it has to save its work. The first event comes
    separately because closing a generator that never started runs nothing.
    """

    media_type = "text/event-stream"

    def __init__(self, first: str, rest: AsyncGenerator[str]) -> None:
        async def body() -> AsyncGenerator[str]:
            yield first
            async for event in rest:
                yield event

        # `X-Accel-Buffering` asks proxies not to bunch up the events.
        super().__init__(body(), headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
        self._rest = rest

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            with anyio.CancelScope(shield=True):
                await self._rest.aclose()
