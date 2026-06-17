"""Classifier agent for routing customer messages to downstream handlers."""

import re

from banking_support.config import OPENAI_MODEL
from banking_support.llm_client import get_openai_client
from banking_support.schemas import ClassificationResponse

_TICKET_QUERY_PATTERN = re.compile(
    r"\b(?:ticket|status)\b|(?:ticket\s*#?\s*)?(\d{6})\b",
    re.IGNORECASE,
)

_CLASSIFIER_SYSTEM_PROMPT = """You classify banking customer support messages into exactly one category:
- Positive Feedback
- Negative Feedback
- Query
- General/Other

Rules:
- Positive Feedback: gratitude, praise, or satisfaction about resolved service.
- Negative Feedback: complaints, dissatisfaction, or unresolved service issues.
- Query: requests to check the status of an existing support ticket number.
- General/Other: unsupported banking questions, gibberish, or messages outside scope.

Return structured JSON only."""


def _rule_based_classification(message: str) -> ClassificationResponse | None:
    """Apply fast regex and keyword rules before calling the LLM.

    Args:
        message: Raw customer message.

    Returns:
        ClassificationResponse | None: Rule-based classification when confident.
    """
    normalized = message.strip()
    if not normalized:
        return ClassificationResponse(
            category="General/Other",
            reasoning="Empty message cannot be classified into a support workflow.",
        )

    if _TICKET_QUERY_PATTERN.search(normalized):
        return ClassificationResponse(
            category="Query",
            reasoning="Message references a ticket number or ticket status request.",
        )

    return None


def classify_message(message: str) -> ClassificationResponse:
    """Classify a customer message using rules first, then OpenAI structured outputs.

    Args:
        message: Raw customer message.

    Returns:
        ClassificationResponse: Structured classification with category and reasoning.

    Side effects:
        May call the OpenAI Chat Completions API when rule-based routing is inconclusive.
    """
    rule_result = _rule_based_classification(message)
    if rule_result is not None:
        return rule_result

    client = get_openai_client()
    completion = client.chat.completions.parse(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": _CLASSIFIER_SYSTEM_PROMPT},
            {"role": "user", "content": message},
        ],
        response_format=ClassificationResponse,
    )

    parsed = completion.choices[0].message.parsed
    if parsed is None:
        return ClassificationResponse(
            category="General/Other",
            reasoning="Classifier returned no structured output; defaulting to General/Other.",
        )
    return parsed
