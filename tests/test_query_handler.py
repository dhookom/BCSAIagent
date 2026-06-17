"""Tests for the query handler agent."""

from banking_support.agents.query_handler import extract_ticket_number, handle_ticket_query


def test_extract_ticket_number_from_message() -> None:
    """Extract a 6-digit ticket number from a natural language query."""
    message = "Could you check the status of ticket 650932?"
    assert extract_ticket_number(message) == "650932"


def test_extract_ticket_number_returns_none_when_missing() -> None:
    """Return None when no ticket number is present."""
    message = "What is your current mortgage interest rate?"
    assert extract_ticket_number(message) is None


def test_handle_ticket_query_returns_status_for_existing_ticket(test_database) -> None:
    """Existing demo ticket 650932 should return its stored status."""
    result = handle_ticket_query("Could you check the status of ticket 650932?")

    assert result["success"] is True
    assert result["ticket_number"] == "650932"
    assert result["status"] == "Resolved"
    assert "Resolved" in result["response"]


def test_handle_ticket_query_returns_not_found_message(test_database) -> None:
    """Unknown ticket numbers should return a helpful not-found response."""
    result = handle_ticket_query("Could you check the status of ticket 999999?")

    assert result["success"] is False
    assert result["ticket_number"] == "999999"
    assert "could not find ticket" in result["response"].lower()


def test_handle_ticket_query_without_number_returns_guidance() -> None:
    """Messages without a ticket number should ask for one."""
    result = handle_ticket_query("Can you check my ticket status?")

    assert result["success"] is False
    assert result["ticket_number"] is None
    assert "6-digit" in result["response"].lower()
