import os
from collections.abc import AsyncGenerator
from pathlib import Path
from time import perf_counter
from uuid import UUID

from anyio import CancelScope, to_thread
from dotenv import load_dotenv

from app.ai.messages import Message
from app.ai.providers.base import StreamingNotSupported
from app.ai.providers.fake import FakeLLMProvider
from app.ai.providers.gemini import GeminiProvider
from app.schemas import ChatResponse
from app.sse import sse_event

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class ChatConfigurationError(RuntimeError):
    pass


def _provider_name() -> str:
    return os.getenv("DOCPILOT_PROVIDER", "fake").strip().lower()


def _select_provider(name: str) -> FakeLLMProvider | GeminiProvider:
    if name == "fake":
        return FakeLLMProvider()
    if name == "gemini" and os.getenv("GEMINI_API_KEY"):
        return GeminiProvider()
    raise ChatConfigurationError()


def generate_reply(messages: list[Message], request_id: UUID) -> ChatResponse:
    provider_name = _provider_name()
    usage: dict[str, object] = {}
    started = perf_counter()
    provider = _select_provider(provider_name)
    try:
        text = provider.generate(messages)
        if isinstance(provider, GeminiProvider):
            usage = provider.last_usage
    finally:
        if isinstance(provider, GeminiProvider):
            provider.client.close()

    return ChatResponse.model_validate(
        {
            "request_id": request_id,
            "text": text,
            "provider": provider_name,
            "model": usage.get("model") or provider.model,
            "input_tokens": usage.get("input_tokens"),
            "output_tokens": usage.get("output_tokens"),
            "total_tokens": usage.get("total_tokens"),
            "latency_seconds": usage.get("latency_seconds", perf_counter() - started),
            "finish_reason": usage.get("finish_reason"),
        }
    )


async def stream_reply(
    messages: list[Message], request_id: UUID
) -> AsyncGenerator[str, None]:
    started = perf_counter()
    provider_name = _provider_name()
    metadata: dict[str, int | str | None] = {
        "input_tokens": None,
        "output_tokens": None,
        "total_tokens": None,
        "finish_reason": None,
    }
    first_text = None
    try:
        if provider_name == "bedrock":
            raise StreamingNotSupported()
        provider = await to_thread.run_sync(_select_provider, provider_name)
        chunks = None
        try:
            chunks = provider.stream(messages)
            yield sse_event(
                "start", request_id=str(request_id), provider=provider_name, model=provider.model
            )
            async for chunk in chunks:
                # Usage is a snapshot. Keep the latest supplied value for each field.
                for field in metadata:
                    value = getattr(chunk, field)
                    if value is not None:
                        metadata[field] = value
                if chunk.text:
                    if first_text is None:
                        first_text = perf_counter() - started
                    yield sse_event("delta", text=chunk.text)
        finally:
            with CancelScope(shield=True):
                try:
                    if chunks is not None:
                        await chunks.aclose()
                finally:
                    if isinstance(provider, GeminiProvider):
                        await provider.aclose()
    except StreamingNotSupported:
        error = ("streaming_unsupported", "The selected provider does not support streaming.")
    except ChatConfigurationError:
        error = ("provider_not_configured", "Chat provider is not configured.")
    except Exception:
        error = ("provider_error", "Chat provider failed.")
    else:
        yield sse_event(
            "done",
            **metadata,
            time_to_first_text_seconds=first_text,
            latency_seconds=perf_counter() - started,
        )
        return

    code, message = error
    yield sse_event("error", request_id=str(request_id), code=code, message=message)
