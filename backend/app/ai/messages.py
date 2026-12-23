from dataclasses import dataclass
from typing import Literal, TypeAlias


Role: TypeAlias = Literal["system", "user", "assistant"]


@dataclass(frozen=True)
class Message:
    """A provider-independent chat message."""

    role: Role
    content: str

    def __post_init__(self) -> None:
        if self.role not in ("system", "user", "assistant"):
            raise ValueError(f"Unsupported message role: {self.role}")


def normalize_messages(messages: list[Message]) -> list[Message]:
    """Return messages with surrounding content whitespace removed."""
    return [Message(role=message.role, content=message.content.strip()) for message in messages]
