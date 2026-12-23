import sys
from pathlib import Path

import tiktoken

sys.stdout.reconfigure(encoding="utf-8")

SAMPLES = {
    "English": "Language models process text as sequences of tokens.",
    "Gujarati": "ગુજરાતી ભાષામાં આ એક નાનું ઉદાહરણ છે.",
    "Python code": 'def greet(name):\n    return f"Hello, {name}!"',
    "Numbers": "2026 3.14159 1000000 42",
    "Special characters": "!@#$%^&*() [] {} <> /\\ | ~",
    "Emojis": "😀 🚀 🌍 👍🏽",
}


def main() -> None:
    encoding = tiktoken.get_encoding("cl100k_base")
    for label, text in SAMPLES.items():
        token_ids = encoding.encode(text)
        print(f"{label}")
        print(f"  Original: {text}")
        print(f"  Characters: {len(text)}")
        print(f"  Words: {len(text.split())}")
        print(f"  Tokens: {len(token_ids)}")
        print(f"  Token IDs: {token_ids}")
    print("\nNote: cl100k_base is used for this educational experiment and may not represent tokenization used by other LLM providers.")


if __name__ == "__main__":
    main()
