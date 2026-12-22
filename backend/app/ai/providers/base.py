from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """Base interface for synchronous language model providers."""

    @abstractmethod
    def generate(self, prompt: str) -> str:
        """Generate a text response for the given prompt."""
        raise NotImplementedError
