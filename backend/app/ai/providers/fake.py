from asyncio import sleep
from collections.abc import AsyncGenerator

from app.ai.messages import Message, normalize_messages
from app.ai.providers.base import LLMProvider, StreamChunk


class FakeLLMProvider(LLMProvider):
    """Deterministic provider for local development and tests."""

    model = "fake"

    def generate(self, messages: list[Message]) -> str:
        normalized = normalize_messages(messages)
        latest_user_message = next(
            (message.content for message in reversed(normalized) if message.role == "user"),
            "",
        )
        return f"Mock response for: {latest_user_message}"

    async def stream(self, messages: list[Message]) -> AsyncGenerator[StreamChunk, None]:
        text = self.generate(messages)
        chunk_size = max(8, len(text) // 10)
        for offset in range(0, len(text), chunk_size):
            await sleep(0.05)
            yield StreamChunk(text=text[offset : offset + chunk_size])
