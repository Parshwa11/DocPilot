import os
from pathlib import Path
from time import perf_counter
from uuid import UUID

from dotenv import load_dotenv

from app.ai.messages import Message
from app.ai.providers.fake import FakeLLMProvider
from app.ai.providers.gemini import GeminiProvider
from app.schemas import ChatResponse

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class ChatConfigurationError(RuntimeError):
    pass


def generate_reply(messages: list[Message], request_id: UUID) -> ChatResponse:
    provider_name = os.getenv("DOCPILOT_PROVIDER", "fake").strip().lower()
    usage: dict[str, object] = {}
    started = perf_counter()

    if provider_name == "fake":
        model = "fake"
        text = FakeLLMProvider().generate(messages)
    elif provider_name == "gemini":
        if not os.getenv("GEMINI_API_KEY"):
            raise ChatConfigurationError()
        # Gemini stores usage on the instance, so each request owns its provider.
        provider = GeminiProvider()
        try:
            text = provider.generate(messages)
            usage = provider.last_usage
            model = provider.model
        finally:
            provider.client.close()
    else:
        raise ChatConfigurationError()

    return ChatResponse.model_validate(
        {
            "request_id": request_id,
            "text": text,
            "provider": provider_name,
            "model": usage.get("model") or model,
            "input_tokens": usage.get("input_tokens"),
            "output_tokens": usage.get("output_tokens"),
            "total_tokens": usage.get("total_tokens"),
            "latency_seconds": usage.get("latency_seconds", perf_counter() - started),
            "finish_reason": usage.get("finish_reason"),
        }
    )
