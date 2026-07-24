import unittest
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
sys.path.append(str(SRC_DIR))

from response_generator import ResponseGenerator


class _BrokenCompletions:
    def create(self, *args, **kwargs):
        raise RuntimeError("OpenAI request failed")


class _BrokenChat:
    completions = _BrokenCompletions()


class _BrokenClient:
    chat = _BrokenChat()


class _RetryableCompletions:
    def __init__(self):
        self.calls = 0

    def create(self, *args, **kwargs):
        self.calls += 1

        if self.calls == 1:
            raise RuntimeError("Temporary OpenAI failure")

        class _Message:
            content = "Recovered response"

        class _Choice:
            message = _Message()

        class _Response:
            choices = [_Choice()]

        return _Response()


class _RetryableChat:
    def __init__(self):
        self.completions = _RetryableCompletions()


class _RetryableClient:
    def __init__(self):
        self.chat = _RetryableChat()


class ResponseGeneratorFallbackTest(unittest.TestCase):
    def test_generate_returns_fallback_when_openai_fails(self):
        generator = ResponseGenerator.__new__(ResponseGenerator)
        generator.client = _BrokenClient()
        generator.model = "gpt-4.1-mini"

        result = generator.generate(
            system_prompt="System prompt",
            user_message="Hello there",
        )

        self.assertIsInstance(result, str)
        self.assertIn("I’m sorry", result)

    def test_generate_retries_transient_openai_failure(self):
        generator = ResponseGenerator.__new__(ResponseGenerator)
        generator.client = _RetryableClient()
        generator.model = "gpt-4.1-mini"

        result = generator.generate(
            system_prompt="System prompt",
            user_message="Hello there",
        )

        self.assertEqual(result, "Recovered response")


if __name__ == "__main__":
    unittest.main()