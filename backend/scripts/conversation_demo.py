import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")

from app.ai.messages import Message
from app.ai.providers.fake import FakeLLMProvider


def main() -> None:
    messages = [
        Message("system", "You are a friendly assistant. Reply briefly."),
        Message("user", "Hi, my name is Maya."),
        Message("assistant", "Hello, Maya! Nice to meet you."),
        Message("user", "What is my name?"),
    ]

    response = FakeLLMProvider().generate(messages)
    print(f"Fake provider response: {response}")
    print("This deterministic mock uses the latest user message; it does not reason or retain memory.")


if __name__ == "__main__":
    main()
