import json
from collections.abc import AsyncGenerator

from anyio import CancelScope, create_task_group
from starlette.responses import StreamingResponse
from starlette.types import Receive, Scope, Send


def sse_event(event: str, **data: object) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


class SSEStreamResponse(StreamingResponse):
    media_type = "text/event-stream"

    def __init__(self, events: AsyncGenerator[str, None]) -> None:
        super().__init__(events, headers={"Cache-Control": "no-cache"})
        self.events = events

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        async with create_task_group() as tasks:
            async def watch_disconnect() -> None:
                await self.listen_for_disconnect(receive)
                tasks.cancel_scope.cancel()

            tasks.start_soon(watch_disconnect)
            try:
                await self.stream_response(send)
            except OSError:
                # ASGI servers may signal a closed connection during a send.
                pass
            finally:
                with CancelScope(shield=True):
                    await self.events.aclose()
                tasks.cancel_scope.cancel()
