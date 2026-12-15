"""Centralized, fail-closed SQLAlchemy connection construction.

This module keeps target selection and transport settings in one place. It never
prints or serializes database credentials.
"""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.engine.base import Engine

from app.config import Settings


def build_engine(configured: Settings) -> Engine | None:
    url_text = configured.resolved_database_url()
    if not url_text:
        return None

    configured.validate_database_target()
    parsed_url = make_url(url_text)
    password = configured.runtime_database_password()
    if parsed_url.password and not password:
        password = parsed_url.password
    # Keep passwords out of the SQLAlchemy URL object so accidental repr/logging
    # cannot expose them. Psycopg receives it through connect_args instead.
    safe_url = parsed_url._replace(password=None)
    connect_args: dict[str, object] = {
        "connect_timeout": configured.database_connect_timeout,
    }
    if password:
        connect_args["password"] = password

    if configured.database_target.strip().lower() in {"cloud", "supabase"}:
        ca_path = configured.cloud_database_ca_path
        if ca_path:
            connect_args["sslmode"] = "verify-full"
            connect_args["sslrootcert"] = str(Path(ca_path).resolve())

    return create_engine(
        safe_url,
        pool_pre_ping=True,
        pool_size=configured.database_pool_size,
        max_overflow=configured.database_max_overflow,
        pool_timeout=configured.database_pool_timeout,
        pool_recycle=configured.database_pool_recycle,
        future=True,
        connect_args=connect_args,
        echo=False,
    )
