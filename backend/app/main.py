from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.chat import ChatConfigurationError, generate_reply, stream_reply
from app.schemas import ChatRequest, ChatResponse
from app.sse import SSEStreamResponse

app = FastAPI(title="DocPilot")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "docpilot"}


@app.exception_handler(RequestValidationError)
async def invalid_request(_request: Request, _exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "detail": {
                "request_id": str(uuid4()),
                "message": "Invalid request. See the request schema in /docs.",
            }
        },
    )


@app.post(
    "/chat",
    responses={
        422: {"description": "Invalid conversation"},
        502: {"description": "Chat provider failed"},
        503: {"description": "Chat provider is not configured"},
    },
)
def chat(request: ChatRequest) -> ChatResponse:
    request_id = uuid4()
    try:
        return generate_reply(request.messages, request_id)
    except ChatConfigurationError:
        raise HTTPException(
            status_code=503,
            detail={"request_id": str(request_id), "message": "Chat provider is not configured."},
        ) from None
    except Exception:
        raise HTTPException(
            status_code=502,
            detail={"request_id": str(request_id), "message": "Chat provider failed."},
        ) from None


@app.post(
    "/chat/stream",
    status_code=200,
    response_class=SSEStreamResponse,
    responses={200: {"content": {"text/event-stream": {"schema": {"type": "string"}}}}},
)
async def chat_stream(request: ChatRequest) -> SSEStreamResponse:
    return SSEStreamResponse(stream_reply(request.messages, uuid4()))
