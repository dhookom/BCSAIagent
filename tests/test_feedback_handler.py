"""Tests for the feedback handler agent."""

from unittest.mock import patch

import pytest
from sqlalchemy.exc import IntegrityError

from banking_support.agents.feedback_handler import (
    create_ticket_with_retry,
    generate_ticket_number,
    handle_negative_feedback,
)
from banking_support.database import get_session, get_ticket_by_number


def test_generate_ticket_number_is_six_digits() -> None:
    """Ticket numbers should always be six-digit strings."""
    ticket_number = generate_ticket_number()
    assert len(ticket_number) == 6
    assert ticket_number.isdigit()


def test_negative_feedback_creates_ticket(test_database) -> None:
    """Negative feedback should create an unresolved ticket in the database."""
    result = handle_negative_feedback(
        "My debit card replacement still hasn't arrived.",
        customer_name="Alex",
    )

    assert result["success"] is True
    assert result["ticket_number"] is not None
    assert len(result["ticket_number"]) == 6

    with get_session(test_database) as session:
        ticket = get_ticket_by_number(session, result["ticket_number"])

    assert ticket is not None
    assert ticket.status == "Unresolved"
    assert ticket.customer_name == "Alex"


@patch("banking_support.agents.feedback_handler.generate_ticket_number")
@patch("banking_support.agents.feedback_handler.get_session")
def test_create_ticket_with_retry_handles_integrity_error(
    mock_get_session,
    mock_generate_ticket_number,
    test_database,
) -> None:
    """Ticket creation should retry when a generated number collides."""
    mock_generate_ticket_number.side_effect = ["111111", "222222"]

    real_get_session = __import__(
        "banking_support.database", fromlist=["get_session"]
    ).get_session

    call_count = {"value": 0}

    def session_side_effect(database_url=None):
        call_count["value"] += 1
        if call_count["value"] == 1:

            class FailingContext:
                def __enter__(self):
                    raise IntegrityError("insert", {}, Exception("duplicate"))

                def __exit__(self, exc_type, exc, tb):
                    return False

            return FailingContext()
        return real_get_session(database_url or test_database)

    mock_get_session.side_effect = session_side_effect

    result = create_ticket_with_retry(
        message="Service was slow.",
        customer_name="Guest",
        max_attempts=3,
    )

    assert result.success is True
    assert result.ticket_number == "222222"
