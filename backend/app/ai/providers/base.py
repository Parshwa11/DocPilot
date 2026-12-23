from abc import ABC, abstractmethod

from app.ai.messages import Message


class LLMProvider(ABC):
    """Base interface for synchronous language model providers."""

    @abstractmethod
    def generate(self, messages: list[Message]) -> str:
        """Generate a text response for structured conversation messages."""
        raise NotImplementedError
