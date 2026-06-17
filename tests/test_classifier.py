"""Tests for the classifier agent."""

from unittest.mock import MagicMock, patch

from banking_support.agents.classifier import classify_message
from banking_support.schemas import ClassificationResponse


def test_rule_based_query_classification() -> None:
    """Ticket status messages should classify as Query without an LLM call."""
    result = classify_message("Could you check the status of ticket 650932?")
    assert result.category == "Query"
    assert "ticket" in result.reasoning.lower()


def test_empty_message_classifies_as_general_other() -> None:
    """Empty messages should fall back to General/Other."""
    result = classify_message("   ")
    assert result.category == "General/Other"


@patch("banking_support.agents.classifier.get_openai_client")
def test_llm_classification_uses_structured_output(mock_get_client) -> None:
    """Non-obvious messages should use OpenAI structured output parsing."""
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client
    mock_parsed = ClassificationResponse(
        category="Negative Feedback",
        reasoning="Customer reports an unresolved service issue.",
    )
    mock_completion = MagicMock()
    mock_completion.choices = [MagicMock(message=MagicMock(parsed=mock_parsed))]
    mock_client.chat.completions.parse.return_value = mock_completion

    result = classify_message("My debit card replacement still has not arrived.")

    assert result.category == "Negative Feedback"
    mock_client.chat.completions.parse.assert_called_once()
