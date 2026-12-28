import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ai.messages import Message
from app.ai.providers.bedrock import BedrockProvider


def main() -> None:
    provider = BedrockProvider(max_tokens=200, temperature=0.2)
    response = provider.generate([Message("user", "In one sentence, what is Amazon Bedrock?")])
    print(response)
    print("Usage metadata:")
    for key, value in provider.last_usage.items():
        if value is not None:
            print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
