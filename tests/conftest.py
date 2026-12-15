"""Safety guards for database-backed tests."""

import os
from urllib.parse import urlsplit

import pytest
from dotenv import load_dotenv

load_dotenv(dotenv_path=".env")


def pytest_configure(config: pytest.Config) -> None:
    """Prevent the test suite from using a remote/cloud PostgreSQL URL."""
    del config
    test_url = os.getenv("TEST_DATABASE_URL", "").strip()
    if not test_url:
        return
    parsed = urlsplit(test_url.replace("postgresql+psycopg", "postgresql", 1))
    if parsed.hostname and parsed.hostname.lower() not in {"localhost", "127.0.0.1", "::1"}:
        raise pytest.UsageError("TEST_DATABASE_URL must point to the isolated local PostgreSQL test database")
