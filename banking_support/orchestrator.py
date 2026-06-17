"""Multi-agent orchestration workflow for banking customer support."""

import re

from banking_support.agents.classifier import classify_message
from banking_support.agents.feedback_handler import (
    handle_negative_feedback,
    handle_positive_feedback,
)
from banking_support.agents.query_handler import extract_ticket_number, handle_ticket_query
from banking_support.database import get_session, log_interaction
from banking_support.schemas import ClassificationCategory, OrchestratorResult

SCOPE_FALLBACK_RESPONSE = (
    "I can help with customer feedback and checking the status of existing "
    "support tickets. For other banking questions, please contact your branch "
    "or use the bank's main support channels."
)

_FOLLOW_UP_PATTERN = re.compile(
    r"\b(that|the)\s+ticket\b|what about|status of it|check (on )?it\b|that one\b",
    re.IGNORECASE,
)

_AGENT_PATHS: dict[ClassificationCategory, str] = {
    "Positive Feedback": "Classifier -> Positive Feedback Handler",
    "Negative Feedback": "Classifier -> Negative Feedback Handler",
    "Query": "Classifier -> Query Handler",
    "General/Other": "Classifier -> Scope Fallback",
}


def _is_ticket_follow_up(message: str) -> bool:
    """Return True when a message likely refers to a prior ticket in the session.

    Args:
        message: Raw customer message.

    Returns:
        bool: True if the message appears to be a ticket follow-up.
    """
    return _FOLLOW_UP_PATTERN.search(message) is not None


def _resolve_query_message(message: str, last_ticket_number: str | None) -> str:
    """Augment a query message with a known ticket number when appropriate.

    Args:
        message: Raw customer message.
        last_ticket_number: Most recent ticket number from the session.

    Returns:
        str: Original or augmented message passed to the query handler.
    """
    if extract_ticket_number(message) is not None:
        return message
    if last_ticket_number and _is_ticket_follow_up(message):
        return f"{message} ticket {last_ticket_number}"
    return message


def process_customer_message(
    customer_message: str,
    customer_name: str = "Guest",
    session_id: str = "default",
    recent_messages: list[str] | None = None,
    last_ticket_number: str | None = None,
) -> OrchestratorResult:
    """Coordinate classifier and downstream agents for a customer message.

    Args:
        customer_message: Raw customer input.
        customer_name: Optional customer name for personalization.
        session_id: Streamlit or application session identifier.
        recent_messages: Optional recent conversation context for display.
        last_ticket_number: Optional last ticket referenced in the session.

    Returns:
        OrchestratorResult: Validated workflow result with routing metadata.

    Side effects:
        May call OpenAI APIs and persist an interaction log row.
    """
    _ = recent_messages
    trimmed_message = customer_message.strip()
    if not trimmed_message:
        result = OrchestratorResult(
            classification="General/Other",
            agent_path=_AGENT_PATHS["General/Other"],
            response="Please enter a message so I can assist you.",
            success=False,
            ticket_number=None,
            reasoning="Empty customer message.",
        )
        with get_session() as session:
            log_interaction(
                session=session,
                session_id=session_id,
                customer_message=customer_message,
                classification=result.classification,
                agent_path=result.agent_path,
                response=result.response,
                success=result.success,
            )
        return result

    classification = classify_message(trimmed_message)
    category = classification.category
    agent_path = _AGENT_PATHS[category]
    ticket_number: str | None = None
    response = ""
    success = True

    if category == "Positive Feedback":
        response = handle_positive_feedback(trimmed_message, customer_name)
    elif category == "Negative Feedback":
        feedback_result = handle_negative_feedback(trimmed_message, customer_name)
        response = feedback_result["response"]
        ticket_number = feedback_result.get("ticket_number")
        success = bool(feedback_result.get("success", True))
    elif category == "Query":
        query_message = _resolve_query_message(trimmed_message, last_ticket_number)
        query_result = handle_ticket_query(query_message)
        response = query_result["response"]
        ticket_number = query_result.get("ticket_number")
        success = bool(query_result.get("success", True))
    else:
        response = SCOPE_FALLBACK_RESPONSE

    result = OrchestratorResult(
        classification=category,
        agent_path=agent_path,
        response=response,
        success=success,
        ticket_number=ticket_number,
        reasoning=classification.reasoning,
    )

    with get_session() as session:
        log_interaction(
            session=session,
            session_id=session_id,
            customer_message=trimmed_message,
            classification=result.classification,
            agent_path=result.agent_path,
            response=result.response,
            success=result.success,
            ticket_number=result.ticket_number,
        )

    return result
