"""Tests for the orchestrator workflow."""

from unittest.mock import patch

from banking_support.database import get_all_interaction_logs, get_session
from banking_support.orchestrator import process_customer_message
from banking_support.schemas import ClassificationResponse


@patch("banking_support.orchestrator.handle_positive_feedback")
@patch("banking_support.orchestrator.classify_message")
def test_orchestrator_routes_positive_feedback(
    mock_classify,
    mock_positive_handler,
    test_database,
) -> None:
    """Positive feedback should route to the positive feedback handler."""
    mock_classify.return_value = ClassificationResponse(
        category="Positive Feedback",
        reasoning="Customer expressed gratitude.",
    )
    mock_positive_handler.return_value = "Thank you for your kind words, Alex!"

    result = process_customer_message(
        customer_message="Thanks for resolving my credit card issue.",
        customer_name="Alex",
        session_id="test-session",
    )

    assert result.classification == "Positive Feedback"
    assert result.success is True
    assert "Thank you" in result.response
    mock_positive_handler.assert_called_once_with(
        "Thanks for resolving my credit card issue.",
        "Alex",
    )


@patch("banking_support.orchestrator.handle_negative_feedback")
@patch("banking_support.orchestrator.classify_message")
def test_orchestrator_routes_negative_feedback(
    mock_classify,
    mock_negative_handler,
    test_database,
) -> None:
    """Negative feedback should route to ticket creation flow."""
    mock_classify.return_value = ClassificationResponse(
        category="Negative Feedback",
        reasoning="Customer complaint detected.",
    )
    mock_negative_handler.return_value = {
        "response": "We apologize for the inconvenience. A new ticket #123456 has been generated, and our team will follow up shortly.",
        "ticket_number": "123456",
        "success": True,
    }

    result = process_customer_message(
        customer_message="My debit card replacement still hasn't arrived.",
        session_id="test-session",
    )

    assert result.classification == "Negative Feedback"
    assert result.ticket_number == "123456"
    assert result.success is True


@patch("banking_support.orchestrator.classify_message")
def test_orchestrator_routes_query_with_demo_ticket(
    mock_classify,
    test_database,
) -> None:
    """Query messages should return the seeded demo ticket status."""
    mock_classify.return_value = ClassificationResponse(
        category="Query",
        reasoning="Ticket status request detected.",
    )

    result = process_customer_message(
        customer_message="Could you check the status of ticket 650932?",
        session_id="test-session",
    )

    assert result.classification == "Query"
    assert result.ticket_number == "650932"
    assert "Resolved" in result.response


@patch("banking_support.orchestrator.classify_message")
def test_orchestrator_routes_general_other(mock_classify, test_database) -> None:
    """Unsupported messages should return the scope fallback response."""
    mock_classify.return_value = ClassificationResponse(
        category="General/Other",
        reasoning="Unsupported banking question.",
    )

    result = process_customer_message(
        customer_message="What is your current mortgage interest rate?",
        session_id="test-session",
    )

    assert result.classification == "General/Other"
    assert result.agent_path == "Classifier -> Scope Fallback"
    assert "support tickets" in result.response.lower()


@patch("banking_support.orchestrator.classify_message")
def test_orchestrator_logs_interaction(mock_classify, test_database) -> None:
    """Every orchestrated message should create an interaction log row."""
    mock_classify.return_value = ClassificationResponse(
        category="General/Other",
        reasoning="Unsupported request.",
    )

    process_customer_message(
        customer_message="What is your current mortgage interest rate?",
        session_id="logging-session",
    )

    with get_session(test_database) as session:
        logs = get_all_interaction_logs(session)

    assert len(logs) == 1
    assert logs[0].session_id == "logging-session"
    assert logs[0].classification == "General/Other"


@patch("banking_support.orchestrator.handle_ticket_query")
@patch("banking_support.orchestrator.classify_message")
def test_orchestrator_uses_last_ticket_for_follow_up(
    mock_classify,
    mock_handle_query,
    test_database,
) -> None:
    """Follow-up ticket references should use the last known ticket number."""
    mock_classify.return_value = ClassificationResponse(
        category="Query",
        reasoning="Likely follow-up ticket question.",
    )
    mock_handle_query.return_value = {
        "response": "Your ticket #650932 is currently marked as: Resolved.",
        "ticket_number": "650932",
        "status": "Resolved",
        "success": True,
    }

    process_customer_message(
        customer_message="What about that ticket?",
        session_id="test-session",
        last_ticket_number="650932",
    )

    mock_handle_query.assert_called_once_with("What about that ticket? ticket 650932")
