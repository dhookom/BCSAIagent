"""Shared OpenAI client factory for agent modules."""

from openai import OpenAI

from banking_support.config import OPENAI_API_KEY

_client: OpenAI | None = None


def get_openai_client() -> OpenAI:
    """Return a singleton OpenAI client configured from environment variables.

    Returns:
        OpenAI: Configured OpenAI SDK client.

    Raises:
        ValueError: If OPENAI_API_KEY is not set.
    """
    global _client
    if _client is None:
        if not OPENAI_API_KEY:
            raise ValueError(
                "OPENAI_API_KEY is not set. Add it to the project .env file."
            )
        _client = OpenAI(api_key=OPENAI_API_KEY)
    return _client
