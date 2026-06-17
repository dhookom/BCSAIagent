"""Database engine, session management, and persistence helpers."""

from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import create_engine, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from banking_support.config import DATABASE_URL, DEFAULT_TICKET_STATUS
from banking_support.models import Base, InteractionLog, SupportTicket

DEMO_TICKET_NUMBER = "650932"
DEMO_TICKET_STATUS = "Resolved"

_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def get_engine(database_url: str | None = None) -> Engine:
    """Create or return the shared SQLAlchemy engine.

    Args:
        database_url: Optional override for the configured database URL.

    Returns:
        Engine: SQLAlchemy engine bound to the SQLite database.
    """
    global _engine
    if _engine is None:
        url = database_url or DATABASE_URL
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        _engine = create_engine(url, connect_args=connect_args)
    return _engine


def get_session_factory(database_url: str | None = None) -> sessionmaker[Session]:
    """Create or return the shared session factory.

    Args:
        database_url: Optional override for the configured database URL.

    Returns:
        sessionmaker[Session]: Factory used to create database sessions.
    """
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(database_url),
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
        )
    return _SessionLocal


@contextmanager
def get_session(database_url: str | None = None) -> Generator[Session, None, None]:
    """Provide a transactional database session scope.

    Args:
        database_url: Optional override for the configured database URL.

    Yields:
        Session: Active SQLAlchemy session that commits on success.
    """
    session = get_session_factory(database_url)()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def reset_database_state() -> None:
    """Dispose cached engine and session factory state.

    Side effects:
        Closes any existing engine connection pool. Intended for tests.
    """
    global _engine, _SessionLocal
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _SessionLocal = None


def init_db(database_url: str | None = None) -> None:
    """Create all database tables if they do not already exist.

    Args:
        database_url: Optional override for the configured database URL.

    Side effects:
        Creates SQLite tables for support tickets and interaction logs.
    """
    engine = get_engine(database_url)
    Base.metadata.create_all(bind=engine)


def seed_demo_data(database_url: str | None = None) -> None:
    """Insert the demo ticket used by the query flow if it is missing.

    Args:
        database_url: Optional override for the configured database URL.

    Side effects:
        Creates tables when needed and may insert ticket 650932 with Resolved status.
    """
    init_db(database_url)
    with get_session(database_url) as session:
        existing = get_ticket_by_number(session, DEMO_TICKET_NUMBER)
        if existing is None:
            create_support_ticket(
                session=session,
                ticket_number=DEMO_TICKET_NUMBER,
                customer_name="Demo Customer",
                message="Demo ticket for query status testing.",
                status=DEMO_TICKET_STATUS,
            )


def get_all_tickets(session: Session) -> list[SupportTicket]:
    """Return all support tickets ordered by newest first.

    Args:
        session: Active SQLAlchemy session.

    Returns:
        list[SupportTicket]: Ticket rows for UI display.
    """
    statement = select(SupportTicket).order_by(SupportTicket.created_at.desc())
    return list(session.execute(statement).scalars().all())


def get_all_interaction_logs(session: Session) -> list[InteractionLog]:
    """Return all interaction logs ordered by newest first.

    Args:
        session: Active SQLAlchemy session.

    Returns:
        list[InteractionLog]: Interaction log rows for UI display.
    """
    statement = select(InteractionLog).order_by(InteractionLog.created_at.desc())
    return list(session.execute(statement).scalars().all())


def update_ticket_status(
    session: Session,
    ticket_number: str,
    status: str,
) -> SupportTicket | None:
    """Update the status of an existing support ticket.

    Args:
        session: Active SQLAlchemy session.
        ticket_number: Customer-facing ticket number.
        status: New ticket status value.

    Returns:
        SupportTicket | None: Updated ticket or None when not found.

    Side effects:
        Updates the ticket row in the database.
    """
    ticket = get_ticket_by_number(session, ticket_number)
    if ticket is None:
        return None
    ticket.status = status
    session.flush()
    return ticket


def create_support_ticket(
    session: Session,
    ticket_number: str,
    customer_name: str,
    message: str,
    status: str = DEFAULT_TICKET_STATUS,
) -> SupportTicket:
    """Insert a new support ticket row.

    Args:
        session: Active SQLAlchemy session.
        ticket_number: Unique 6-digit customer-facing ticket number.
        customer_name: Customer name or default guest label.
        message: Original negative feedback message.
        status: Ticket status, defaulting to Unresolved.

    Returns:
        SupportTicket: Persisted ticket ORM instance.

    Raises:
        IntegrityError: If ticket_number violates the unique constraint.
    """
    ticket = SupportTicket(
        ticket_number=ticket_number,
        customer_name=customer_name,
        message=message,
        status=status,
    )
    session.add(ticket)
    session.flush()
    return ticket


def get_ticket_by_number(
    session: Session,
    ticket_number: str,
) -> SupportTicket | None:
    """Fetch a support ticket by its customer-facing number.

    Args:
        session: Active SQLAlchemy session.
        ticket_number: 6-digit ticket number to look up.

    Returns:
        SupportTicket | None: Matching ticket or None if not found.
    """
    statement = select(SupportTicket).where(
        SupportTicket.ticket_number == ticket_number
    )
    return session.execute(statement).scalar_one_or_none()


def log_interaction(
    session: Session,
    session_id: str,
    customer_message: str,
    classification: str,
    agent_path: str,
    response: str,
    success: bool,
    ticket_number: str | None = None,
) -> InteractionLog:
    """Persist an interaction log entry for auditing and UI display.

    Args:
        session: Active SQLAlchemy session.
        session_id: Streamlit or application session identifier.
        customer_message: Original customer input.
        classification: Classifier output category.
        agent_path: Route taken through the multi-agent workflow.
        response: Final response shown to the customer.
        success: Whether the workflow completed successfully.
        ticket_number: Optional ticket number created or queried.

    Returns:
        InteractionLog: Persisted interaction log ORM instance.
    """
    log_entry = InteractionLog(
        session_id=session_id,
        customer_message=customer_message,
        classification=classification,
        agent_path=agent_path,
        ticket_number=ticket_number,
        response=response,
        success=success,
    )
    session.add(log_entry)
    session.flush()
    return log_entry


def is_integrity_error(error: Exception) -> bool:
    """Return True when an exception is a SQLAlchemy integrity violation.

    Args:
        error: Exception raised during database operations.

    Returns:
        bool: True if the error is an IntegrityError.
    """
    return isinstance(error, IntegrityError)
