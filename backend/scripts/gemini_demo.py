import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ai.messages import Message
from app.ai.providers.gemini import GeminiProvider


def main() -> None:
    provider = GeminiProvider(max_tokens=200, temperature=0.2, max_retries=0)
    messages = [
        Message("system", "You are a helpful AI engineering mentor."),
        Message("user", "My name is Parshwa."),
        Message("assistant", "Hello Parshwa, how can I help you?"),
        Message("user", "What is my name and explain RAG in two sentences?"),
    ]
    response = provider.generate(messages)
    print(response)
    print("Usage metadata:")
    for key, value in provider.last_usage.items():
        if value is not None:
            print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
