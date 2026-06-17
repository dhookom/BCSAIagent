"""Query handler agent for ticket status lookups."""

import re

from banking_support.database import get_session, get_ticket_by_number
from banking_support.schemas import QueryResult

_TICKET_NUMBER_PATTERN = re.compile(r"\b(\d{6})\b")


def extract_ticket_number(message: str) -> str | None:
    """Extract the first 6-digit ticket number from a customer message.

    Args:
        message: Raw customer message.

    Returns:
        str | None: Extracted ticket number or None when not found.
    """
    match = _TICKET_NUMBER_PATTERN.search(message)
    if match is None:
        return None
    return match.group(1)


def handle_ticket_query(message: str) -> dict:
    """Look up a ticket status and return a customer-facing response.

    Args:
        message: Raw customer message that should contain a ticket number.

    Returns:
        dict: Serialized QueryResult fields for downstream orchestration.

    Side effects:
        Reads from the support_tickets table when a ticket number is present.
    """
    ticket_number = extract_ticket_number(message)
    if ticket_number is None:
        result = QueryResult(
            response=(
                "I could not find a ticket number in your message. "
                "Please provide a 6-digit ticket number, for example: ticket 650932."
            ),
            ticket_number=None,
            status=None,
            success=False,
        )
        return result.model_dump()

    with get_session() as session:
        ticket = get_ticket_by_number(session, ticket_number)

    if ticket is None:
        result = QueryResult(
            response=(
                f"I could not find ticket #{ticket_number}. "
                "Please verify the number and try again."
            ),
            ticket_number=ticket_number,
            status=None,
            success=False,
        )
        return result.model_dump()

    response = (
        f"Your ticket #{ticket_number} is currently marked as: {ticket.status}."
    )
    result = QueryResult(
        response=response,
        ticket_number=ticket_number,
        status=ticket.status,
        success=True,
    )
    return result.model_dump()
