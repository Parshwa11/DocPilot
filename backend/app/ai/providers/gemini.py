"""Google Gemini provider using the official Google GenAI SDK."""

import os
import time
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

from anyio import CancelScope, to_thread
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from app.ai.messages import Message, normalize_messages
from app.ai.providers.base import LLMProvider, StreamChunk


class GeminiProvider(LLMProvider):
    """Gemini provider with synchronous generation and async streaming."""

    def __init__(
        self,
        model: str = "gemini-3.1-flash-lite",
        max_tokens: int = 200,
        temperature: float = 0.2,
        *,
        api_key: str | None = None,
        max_retries: int = 2,
    ) -> None:
        load_dotenv(Path(__file__).resolve().parents[3] / ".env")
        key = api_key or os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY is missing. Set it in backend/.env.")

        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.last_usage: dict[str, object] = {}
        self.client = genai.Client(
            api_key=key,
            http_options=types.HttpOptions(
                retry_options=types.HttpRetryOptions(attempts=max_retries)
            ),
        )

    def _prepare_request(
        self, messages: list[Message]
    ) -> tuple[list[types.Content], types.GenerateContentConfig]:
        normalized = normalize_messages(messages)
        system_instruction = "\n\n".join(
            message.content for message in normalized if message.role == "system"
        ) or None
        contents = [
            types.Content(
                role="model" if message.role == "assistant" else message.role,
                parts=[types.Part.from_text(text=message.content)],
            )
            for message in normalized
            if message.role != "system"
        ]
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            max_output_tokens=self.max_tokens,
            temperature=self.temperature,
        )
        return contents, config

    def generate(self, messages: list[Message]) -> str:
        contents, config = self._prepare_request(messages)
        started = time.perf_counter()
        try:
            response = self.client.models.generate_content(
                model=self.model, contents=contents, config=config
            )
        except errors.APIError as exc:
            code = getattr(exc, "code", None)
            status = str(getattr(exc, "status", "") or "").upper()
            if code in (401, 403) or status in {"PERMISSION_DENIED", "UNAUTHENTICATED"}:
                detail = "Gemini rejected the API key or the key lacks permission. Check GEMINI_API_KEY."
            elif code == 429 or status == "RESOURCE_EXHAUSTED":
                detail = "Gemini quota is exhausted or rate limited. Check the project quota and try later."
            elif code == 404 or status == "NOT_FOUND":
                detail = f"Gemini model {self.model!r} is unavailable. Check the model name and access."
            else:
                detail = f"Gemini request failed (status {code or 'unknown'})."
            raise RuntimeError(detail) from exc

        usage = getattr(response, "usage_metadata", None)
        self.last_usage = {
            "text": getattr(response, "text", None),
            "input_tokens": _get(usage, "prompt_token_count"),
            "output_tokens": _get(usage, "candidates_token_count"),
            "thinking_tokens": _get(usage, "thoughts_token_count"),
            "total_tokens": _get(usage, "total_token_count"),
            "model": getattr(response, "model_version", None) or self.model,
            "latency_seconds": time.perf_counter() - started,
            "finish_reason": _finish_reason(response),
        }
        return getattr(response, "text", None) or ""

    async def stream(self, messages: list[Message]) -> AsyncGenerator[StreamChunk, None]:
        contents, config = self._prepare_request(messages)
        responses = await self.client.aio.models.generate_content_stream(
            model=self.model, contents=contents, config=config
        )
        try:
            async for response in responses:
                usage = response.usage_metadata
                yield StreamChunk(
                    text=response.text or "",
                    input_tokens=usage.prompt_token_count if usage else None,
                    output_tokens=usage.candidates_token_count if usage else None,
                    total_tokens=usage.total_token_count if usage else None,
                    finish_reason=_finish_reason(response),
                )
        finally:
            with CancelScope(shield=True):
                await responses.aclose()

    async def aclose(self) -> None:
        try:
            await self.client.aio.aclose()
        finally:
            await to_thread.run_sync(self.client.close)


def _get(obj: Any, name: str) -> object | None:
    return getattr(obj, name, None) if obj is not None else None


def _finish_reason(response: Any) -> str | None:
    candidates = getattr(response, "candidates", None) or []
    reason = getattr(candidates[0], "finish_reason", None) if candidates else None
    return getattr(reason, "name", None) or (str(reason) if reason is not None else None)
