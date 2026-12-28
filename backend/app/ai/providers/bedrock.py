import time

import boto3
from botocore.exceptions import (
    ClientError,
    NoCredentialsError,
    ProfileNotFound,
    TokenRetrievalError
)

from app.ai.messages import Message, normalize_messages
from app.ai.providers.base import LLMProvider


class BedrockProvider(LLMProvider):
    """Synchronous Amazon Bedrock Converse provider."""

    def __init__(self, profile_name: str = "docpilot-dev", region_name: str = "us-east-1",
                 model_id: str = "amazon.nova-micro-v1:0", max_tokens: int = 200,
                 temperature: float = 0.2) -> None:
        self.model_id = model_id
        self.max_tokens = max_tokens
        self.temperature = temperature
        session = boto3.Session(profile_name=profile_name, region_name=region_name)
        self.client = session.client("bedrock-runtime")
        self.last_usage: dict[str, object] = {}

    def generate(self, messages: list[Message]) -> str:
        normalized = normalize_messages(messages)
        system = [{"text": m.content} for m in normalized if m.role == "system"]
        conversation = [{"role": m.role, "content": [{"text": m.content}]}
                        for m in normalized if m.role != "system"]
        started = time.perf_counter()
        try:
            response = self.client.converse(
                modelId=self.model_id, messages=conversation,
                system=system,
                inferenceConfig={"maxTokens": self.max_tokens, "temperature": self.temperature},
            )
        except NoCredentialsError as exc:
            raise RuntimeError("No AWS credentials found for profile docpilot-dev.") from exc
        except ProfileNotFound as exc:
            raise RuntimeError("AWS profile docpilot-dev was not found.") from exc
        except TokenRetrievalError as exc:
            raise RuntimeError("Could not retrieve AWS credentials for profile docpilot-dev; refresh its credentials and retry.") from exc
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            message = exc.response.get("Error", {}).get("Message", str(exc))
            if code in {"ExpiredToken", "ExpiredTokenException", "InvalidClientTokenId"}:
                detail = "AWS credentials have expired or are invalid; refresh profile docpilot-dev."
            elif code in {"AccessDenied", "AccessDeniedException", "UnauthorizedException"}:
                detail = f"Access denied calling Bedrock: {message}"
            elif code in {"ResourceNotFoundException", "ModelNotReadyException", "ValidationException"}:
                detail = f"Bedrock model {self.model_id!r} is unavailable: {message}"
            else:
                detail = f"Bedrock Converse request failed ({code}): {message}"
            raise RuntimeError(detail) from exc

        usage = response.get("usage", {})
        inp, out = usage.get("inputTokens", 0), usage.get("outputTokens", 0)
        self.last_usage = {"input_tokens": inp, "output_tokens": out, "total_tokens": inp + out,
                           "latency_seconds": time.perf_counter() - started,
                           "stop_reason": response.get("stopReason"),
                           "request_id": response.get("ResponseMetadata", {}).get("RequestId")}
        return "".join(part.get("text", "") for part in response.get("output", {}).get("message", {}).get("content", []))
