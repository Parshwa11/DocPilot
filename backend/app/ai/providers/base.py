from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from dataclasses import dataclass

from app.ai.messages import Message


@dataclass(frozen=True)
class StreamChunk:
    text: str = ""
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    finish_reason: str | None = None


class StreamingNotSupported(NotImplementedError):
    pass


class LLMProvider(ABC):
    """Synchronous generation with optional asynchronous streaming."""

    @abstractmethod
    def generate(self, messages: list[Message]) -> str:
        """Generate a text response for structured conversation messages."""
        raise NotImplementedError

    def stream(self, messages: list[Message]) -> AsyncGenerator[StreamChunk, None]:
        """Yield text deltas and the latest available metadata."""
        raise StreamingNotSupported()
