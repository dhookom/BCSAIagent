"""Shared Pydantic schemas for agent and orchestrator responses."""

from typing import Literal

from pydantic import BaseModel, Field

ClassificationCategory = Literal[
    "Positive Feedback",
    "Negative Feedback",
    "Query",
    "General/Other",
]


class ClassificationResponse(BaseModel):
    """Structured classifier output returned by the LLM."""

    category: ClassificationCategory = Field(
        description="The classified category of the customer message."
    )
    reasoning: str = Field(
        description="Brief explanation for why this category was selected."
    )


class OrchestratorResult(BaseModel):
    """Validated response object returned from the multi-agent workflow."""

    classification: ClassificationCategory
    agent_path: str
    response: str
    success: bool
    ticket_number: str | None = None
    reasoning: str | None = None


class FeedbackResult(BaseModel):
    """Structured result from positive or negative feedback handling."""

    response: str
    ticket_number: str | None = None
    success: bool = True


class QueryResult(BaseModel):
    """Structured result from a ticket status query."""

    response: str
    ticket_number: str | None = None
    status: str | None = None
    success: bool = True
