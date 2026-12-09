"""Run Phase 13H browser verification against the isolated PostgreSQL test DB.

This helper never uses the application database name.  It derives the test URL
from the local scoped application URL when TEST_DATABASE_URL is not populated,
and it keeps credentials out of stdout and error messages.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
FIXTURE_PREFIX = "phase13h-"
FIXTURE_PASSWORD = "Phase13HBrowserTest123"
FIXTURE_EMAILS = {
    "candidate": f"{FIXTURE_PREFIX}candidate@example.com",
    "employer": f"{FIXTURE_PREFIX}employer@example.com",
    "administrator": f"{FIXTURE_PREFIX}admin@example.com",
}


def _load_local_env() -> None:
    env_file = PROJECT_ROOT / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _test_database_url() -> str:
    configured = os.getenv("TEST_DATABASE_URL", "").strip()
    if configured:
        return configured
    application_url = os.getenv("DATABASE_URL", "").strip()
    if not application_url:
        raise RuntimeError("A local database URL is required; no credentials were printed.")
    normalized = application_url.replace("postgresql+psycopg", "postgresql", 1)
    parsed = urlsplit(normalized)
    if not parsed.scheme or not parsed.hostname:
        raise RuntimeError("The configured database URL is invalid.")
    test_name = os.getenv("APP_TEST_DATABASE_NAME", "cv_analyzer_test").strip()
    return urlunsplit((parsed.scheme, parsed.netloc, f"/{test_name}", parsed.query, parsed.fragment)).replace(
        "postgresql://", "postgresql+psycopg://", 1
    )


def _configure_test_environment() -> None:
    _load_local_env()
    os.environ["DATABASE_URL"] = _test_database_url()
    os.environ["APP_ENV"] = "test"


def _remove_fixture_data(session) -> None:
    from sqlalchemy import delete, select

    from app.models import Report, Resume, User
    from app.storage.report_storage import delete_report
    from app.storage.resume_storage import delete_stored_file
    from app.models import CandidateProfile

    users = list(session.scalars(select(User).where(User.email.like(f"{FIXTURE_PREFIX}%"))).all())
    user_ids = [user.id for user in users]
    if not user_ids:
        return
    reports = list(session.scalars(select(Report).where(Report.owner_user_id.in_(user_ids))).all())
    resumes = list(
        session.scalars(
            select(Resume).where(
                Resume.candidate.has(
                    CandidateProfile.user.has(User.email.like(f"{FIXTURE_PREFIX}%"))
                )
            )
        ).all()
    )
    for report in reports:
        delete_report(report.storage_uri)
    for resume in resumes:
        delete_stored_file(resume.storage_uri)
    session.execute(delete(User).where(User.id.in_(user_ids)))
    session.commit()


def prepare_fixtures() -> None:
    from app.core.security import hash_password
    from app.database.session import SessionLocal
    from app.models import User

    with SessionLocal() as session:
        _remove_fixture_data(session)
        session.add(
            User(
                email=FIXTURE_EMAILS["administrator"],
                password_hash=hash_password(FIXTURE_PASSWORD),
                role="administrator",
                status="active",
            )
        )
        session.commit()
    print("Phase 13H isolated fixtures prepared.")


def cleanup_fixtures() -> None:
    from app.database.session import SessionLocal

    with SessionLocal() as session:
        _remove_fixture_data(session)
    print("Phase 13H isolated fixtures cleaned.")


def run_server(host: str, port: int) -> None:
    import uvicorn

    uvicorn.run("app.main:app", host=host, port=port, log_level="warning")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--cleanup", action="store_true")
    parser.add_argument("--server", action="store_true")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if sum(bool(value) for value in (args.prepare, args.cleanup, args.server)) != 1:
        parser.error("choose exactly one of --prepare, --cleanup or --server")
    _configure_test_environment()
    if args.prepare:
        prepare_fixtures()
    elif args.cleanup:
        cleanup_fixtures()
    else:
        run_server(args.host, args.port)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # Keep credentials and database URLs out of reports.
        print(f"Phase 13H fixture/server operation failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
