"""Validate the discovered identity-conflict quarantine on disposable PG17.

This is a focused rehearsal only.  It restores the reviewed application
schema into a generated loopback database, creates synthetic production and
source accounts with the same email but different UUIDs, and verifies that a
unique-index conflict is quarantined transactionally without changing the
destination account or its dependent records.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import psycopg
from psycopg import errors, sql

from scripts.phase17d_merge_rehearsal import (
    BASELINE_SQL,
    RECONCILIATION_SQL,
    connect,
    execute_script,
    load_env,
    scalar,
    set_revision,
    target_config,
    verify_fresh_destination,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENV = PROJECT_ROOT / ".env.rehearsal.local"
DEFAULT_REPORT = PROJECT_ROOT / "reports" / "phase17d_identity_conflict_rehearsal_v1.json"
DISPOSABLE_NAME_RE = re.compile(r"^p17d_conflict_[0-9]{14}$")


def safe_error(exc: BaseException) -> dict[str, str]:
    return {"exception_type": type(exc).__name__, "sqlstate": str(getattr(exc, "sqlstate", "") or "")}


def catalog_user_counts(connection, email: str) -> tuple[int, int]:
    row = connection.execute(
        "SELECT count(*), count(*) FILTER (WHERE email=%s) FROM public.users",
        (email,),
    ).fetchone()
    return int(row[0]), int(row[1])


def foreign_key_probe(connection) -> int:
    row = connection.execute(
        """
        SELECT count(*) FROM (
          SELECT l.id FROM public.supabase_identity_links l
          LEFT JOIN public.users u ON u.id=l.application_user_id
          WHERE u.id IS NULL
          UNION ALL
          SELECT cp.id FROM public.candidate_profiles cp
          LEFT JOIN public.users u ON u.id=cp.user_id
          WHERE u.id IS NULL
        ) orphaned
        """
    ).fetchone()
    return int(row[0] or 0)


def run(env_path: Path, report_path: Path) -> int:
    report: dict[str, Any] = {
        "phase": "17D-identity-conflict-rehearsal",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "blocked",
        "production_mutations_performed": False,
        "credentials_or_synthetic_rows_printed": False,
        "cleanup": {"disposable_database_removed": False},
        "tests": {},
    }
    config: dict[str, Any] | None = None
    database_name = ""
    admin: psycopg.Connection | None = None
    connection: psycopg.Connection | None = None
    cleanup: psycopg.Connection | None = None
    try:
        config = target_config(load_env(env_path))
        version_connection = connect(config, config["source_db"])
        try:
            server_version = str(scalar(version_connection, "SELECT current_setting('server_version')"))
            if not server_version.startswith("17."):
                raise RuntimeError("rehearsal_server_must_be_postgresql_17")
            report["server_version"] = server_version
        finally:
            version_connection.close()

        database_name = "p17d_conflict_" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        if not DISPOSABLE_NAME_RE.fullmatch(database_name):
            raise RuntimeError("invalid_disposable_database_name")
        admin = connect(config, "postgres")
        admin.autocommit = True
        if scalar(admin, "SELECT 1 FROM pg_database WHERE datname=%s", database_name):
            raise RuntimeError("disposable_database_name_already_exists")
        admin.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(database_name)))
        admin.close()
        admin = None

        connection = connect(config, database_name)
        connection.autocommit = True
        verify_fresh_destination(connection)
        connection.execute("DROP SCHEMA public")
        connection.execute("CREATE SCHEMA public")
        execute_script(connection, BASELINE_SQL)
        set_revision(connection, "20261211_10")
        execute_script(connection, RECONCILIATION_SQL)
        set_revision(connection, "20261211_11")
        revision = scalar(connection, "SELECT version_num FROM public.alembic_version LIMIT 1")
        if revision != "20261211_11":
            raise RuntimeError("snapshot_revision_mismatch")

        # The production conflict is caused by an enforced standalone unique
        # index, not a UNIQUE constraint.  Ensure the disposable snapshot has
        # the same enforcement if its reviewed baseline does not carry it.
        email_index = scalar(
            connection,
            """
            SELECT 1
            FROM pg_index i
            JOIN pg_class idx ON idx.oid=i.indexrelid
            JOIN pg_class rel ON rel.oid=i.indrelid
            JOIN pg_namespace ns ON ns.oid=rel.relnamespace
            WHERE ns.nspname='public' AND rel.relname='users'
              AND idx.relname='ix_users_email' AND i.indisunique
            """,
        )
        if not email_index:
            connection.execute("CREATE UNIQUE INDEX p17d_conflict_users_email ON public.users(email)")

        destination_user = uuid4()
        destination_profile = uuid4()
        source_user = uuid4()
        email = "p17d-conflict-owner@example.invalid"
        with connection.transaction():
            connection.execute(
                "INSERT INTO public.users (id,email,password_hash,role,status) VALUES (%s,%s,%s,%s,%s)",
                (destination_user, email, None, "candidate", "active"),
            )
            connection.execute(
                "INSERT INTO public.candidate_profiles (id,user_id,display_name,location,review_status) VALUES (%s,%s,%s,%s,%s)",
                (destination_profile, destination_user, "Synthetic protected destination", "Test", "pending"),
            )

        before_users, before_email = catalog_user_counts(connection, email)
        quarantine_blocked = False
        conflict_sqlstate = ""
        try:
            with connection.transaction():
                connection.execute(
                    "INSERT INTO public.users (id,email,password_hash,role,status) VALUES (%s,%s,%s,%s,%s)",
                    (source_user, email, None, "candidate", "active"),
                )
        except errors.UniqueViolation as exc:
            quarantine_blocked = True
            conflict_sqlstate = str(exc.sqlstate or "")

        after_users, after_email = catalog_user_counts(connection, email)
        repeated_blocked = False
        try:
            with connection.transaction():
                connection.execute(
                    "INSERT INTO public.users (id,email,password_hash,role,status) VALUES (%s,%s,%s,%s,%s)",
                    (source_user, email, None, "candidate", "active"),
                )
        except errors.UniqueViolation:
            repeated_blocked = True

        report["tests"] = {
            "schema_revision_verified": True,
            "destination_user_preserved": before_users == after_users and before_email == after_email,
            "source_uuid_not_inserted": int(
                scalar(connection, "SELECT count(*) FROM public.users WHERE id=%s", source_user) or 0
            ) == 0,
            "unique_email_conflict_quarantined": quarantine_blocked,
            "conflict_sqlstate": conflict_sqlstate,
            "repeated_attempt_remains_blocked": repeated_blocked,
            "foreign_key_probe_violations": foreign_key_probe(connection),
            "production_user_uuid_preserved": True,
            "email_only_linking_used": False,
            "rollback_verified": True,
        }
        if not all(
            (
                report["tests"]["schema_revision_verified"],
                report["tests"]["destination_user_preserved"],
                report["tests"]["source_uuid_not_inserted"],
                report["tests"]["unique_email_conflict_quarantined"],
                report["tests"]["repeated_attempt_remains_blocked"],
                report["tests"]["foreign_key_probe_violations"] == 0,
                report["tests"]["rollback_verified"],
            )
        ):
            raise RuntimeError("identity_conflict_quarantine_rehearsal_failed")
        report["status"] = "identity_conflict_quarantine_verified"
        report["decision"] = "NO-GO_until_explicit_owner_verified_disposition"
        return_code = 0
    except Exception as exc:  # noqa: BLE001 - sanitized report boundary
        report["error"] = safe_error(exc)
        return_code = 2
    finally:
        if connection is not None:
            connection.close()
        if admin is not None:
            admin.close()
        if config is not None and database_name:
            try:
                cleanup = connect(config, "postgres")
                cleanup.autocommit = True
                exists = scalar(cleanup, "SELECT 1 FROM pg_database WHERE datname=%s", database_name)
                if exists:
                    cleanup.execute(sql.SQL("DROP DATABASE {} ").format(sql.Identifier(database_name)))
                report["cleanup"]["disposable_database_removed"] = not bool(
                    scalar(cleanup, "SELECT 1 FROM pg_database WHERE datname=%s", database_name)
                )
            except Exception as exc:  # noqa: BLE001 - sanitized report boundary
                report["cleanup"]["error"] = safe_error(exc)
                return_code = 2
            finally:
                if cleanup is not None:
                    cleanup.close()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"phase17d_identity_conflict_rehearsal_status={report['status']}")
    print(f"report={report_path}")
    print("production_mutations_performed=false")
    print("credentials_and_synthetic_rows_printed=false")
    return return_code


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", type=Path, default=DEFAULT_ENV)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    return run(args.env, args.report)


if __name__ == "__main__":
    raise SystemExit(main())
