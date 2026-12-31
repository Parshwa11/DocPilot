from uuid import UUID

from pydantic import BaseModel, Field

from app.ai.messages import Message


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1)


class ChatResponse(BaseModel):
    request_id: UUID
    text: str
    provider: str
    model: str
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    latency_seconds: float
    finish_reason: str | None
