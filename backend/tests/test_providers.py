import pytest

from app.ai.providers.fake import FakeLLMProvider


@pytest.mark.parametrize(
    "prompt",
    ["Summarize this document.", "What is DocPilot?", ""],
)
def test_fake_provider_returns_prompt_in_response(prompt: str) -> None:
    provider = FakeLLMProvider()

    assert provider.generate(prompt) == f"Mock response for: {prompt}"
