"""Shared pytest fixtures for database-backed tests."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

import banking_support.config as config
from banking_support.database import init_db, reset_database_state, seed_demo_data


@pytest.fixture
def test_database(tmp_path) -> Iterator[str]:
    """Provide an isolated SQLite database for each test.

    Args:
        tmp_path: Pytest temporary directory fixture.

    Yields:
        str: SQLite database URL for the isolated test database.
    """
    reset_database_state()
    database_path = tmp_path / "test_support.db"
    database_url = f"sqlite:///{database_path}"
    original_url = config.DATABASE_URL
    config.DATABASE_URL = database_url
    init_db(database_url)
    seed_demo_data(database_url)
    yield database_url
    reset_database_state()
    config.DATABASE_URL = original_url
