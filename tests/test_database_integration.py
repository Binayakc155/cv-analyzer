import os
import uuid

import pytest
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.session import Base
from app.models import CandidateProfile, Resume, User


TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is not configured")


def database_connect_args() -> dict[str, str]:
    password = os.getenv("POSTGRES_APP_PASSWORD")
    return {"password": password} if password else {}


def test_postgresql_schema_indexes_and_constraints() -> None:
    engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True, connect_args=database_connect_args())
    inspector = inspect(engine)
    assert set(inspector.get_table_names()) >= set(Base.metadata.tables)
    assert len(Base.metadata.tables) == 23
    assert "supabase_identity_links" in Base.metadata.tables
    assert any(index["name"] == "ix_ranking_results_run_rank" for index in inspector.get_indexes("ranking_results"))
    assert any(index.get("unique") and index["column_names"] == ["email"] for index in inspector.get_indexes("users"))


def test_postgresql_crud_unique_fk_and_rollback() -> None:
    engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True, connect_args=database_connect_args())
    email = f"integration-{uuid.uuid4()}@example.invalid"
    with Session(engine) as session:
        user = User(email=email, role="candidate")
        session.add(user)
        session.flush()
        candidate = CandidateProfile(user_id=user.id, display_name="Integration Candidate")
        session.add(candidate)
        session.commit()
        user_id = user.id
        candidate_id = candidate.id

        duplicate = User(email=email, role="candidate")
        session.add(duplicate)
        with pytest.raises(IntegrityError):
            session.flush()
        session.rollback()

        session.add(Resume(candidate_id=uuid.uuid4(), storage_uri="test://missing", original_filename="x.txt", content_sha256="0" * 64))
        with pytest.raises(IntegrityError):
            session.flush()
        session.rollback()

        transient = User(email=f"rollback-{uuid.uuid4()}@example.invalid", role="candidate")
        session.add(transient)
        session.flush()
        transient_id = transient.id
        session.rollback()
        assert session.get(User, transient_id) is None

        session.delete(session.get(CandidateProfile, candidate_id))
        session.delete(session.get(User, user_id))
        session.commit()
