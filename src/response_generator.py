"""
OpenAI response generator.
"""

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover - handled at runtime
    OpenAI = None

from config import (
    OPENAI_API_KEY,
    OPENAI_MODEL,
    TEMPERATURE,
    MAX_TOKENS
)

from utils import get_logger


logger = get_logger(__name__)


class ResponseGenerator:

    def __init__(self):

        if not OPENAI_API_KEY:

            raise ValueError("OPENAI_API_KEY not found.")

        self.client = None

        if OpenAI is None:

            logger.warning(
                "OpenAI Python package not installed; using fallback mode."
            )

        else:

            self.client = OpenAI(
                api_key=OPENAI_API_KEY.strip()
            )

        self.model = OPENAI_MODEL

        logger.info("ResponseGenerator initialized.")

    def _fallback_response(self, user_message):

        return (
            "I’m sorry, I couldn’t generate a response right now. "
            "Please try again in a moment."
        )

    def generate(

        self,

        system_prompt,

        user_message,

        history=None,

        temperature=TEMPERATURE,

        max_tokens=MAX_TOKENS

    ):

        if history is None:

            history = []

        if self.client is None:

            logger.warning(
                "OpenAI client unavailable. Returning fallback response."
            )

            return self._fallback_response(user_message)

        messages = [

            {

                "role": "system",

                "content": system_prompt

            }

        ]

        messages.extend(history)

        messages.append(

            {

                "role": "user",

                "content": user_message

            }

        )

        logger.info("Sending request to OpenAI...")

        last_error = None

        for attempt in range(3):

            try:

                response = self.client.chat.completions.create(

                    model=self.model,

                    messages=messages,

                    temperature=temperature,

                    max_tokens=max_tokens

                )

                content = response.choices[0].message.content.strip()

                if not content:
                    raise RuntimeError("OpenAI returned an empty message.")

                logger.info("Response received.")

                return content

            except Exception as exc:

                last_error = exc

                logger.warning(
                    "OpenAI request failed on attempt %s/%s: %s",
                    attempt + 1,
                    3,
                    str(exc)
                )

                if attempt == 2:
                    break

        logger.exception(
            "OpenAI request failed after retries. Returning fallback response.",
            exc_info=last_error
        )

        return self._fallback_response(user_message)