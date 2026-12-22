from app.ai.providers.base import LLMProvider


class FakeLLMProvider(LLMProvider):
    """Deterministic provider for local development and tests."""

    def generate(self, prompt: str) -> str:
        return f"Mock response for: {prompt}"
