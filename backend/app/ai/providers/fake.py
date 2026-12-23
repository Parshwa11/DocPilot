from app.ai.messages import Message, normalize_messages
from app.ai.providers.base import LLMProvider


class FakeLLMProvider(LLMProvider):
    """Deterministic provider for local development and tests."""

    def generate(self, messages: list[Message]) -> str:
        normalized = normalize_messages(messages)
        latest_user_message = next(
            (message.content for message in reversed(normalized) if message.role == "user"),
            "",
        )
        return f"Mock response for: {latest_user_message}"
