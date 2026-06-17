"""Application configuration loaded from environment variables."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///support_tickets.db")

DEFAULT_CUSTOMER_NAME: str = "Guest"
DEFAULT_TICKET_STATUS: str = "Unresolved"
TICKET_NUMBER_LENGTH: int = 6
MAX_TICKET_CREATE_ATTEMPTS: int = 5
