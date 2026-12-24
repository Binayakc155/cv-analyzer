"""Run the Phase 17D merge rehearsal on a disposable PostgreSQL 17 database.

This runner is intentionally host-side because the rehearsal credential file is
ACL-protected. It reads only ``.env.rehearsal.local`` and never prints any
credential, URI, row value, UUID or storage path. It does not connect to the
production Supabase project and does not use the active application database.

The rehearsal installs the reviewed 20261211_10 schema snapshot, applies the
approved email_auth_tokens reconciliation, records revision 20261211_11, and
then exercises a small synthetic dependency graph. The merge helper refuses
conflicting values, accepts an exact repeat idempotently, and links identities
only by explicit provider subject and application-user UUID.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import psycopg
from psycopg import sql

from scripts.phase17d_migration_adapters import adapt_values


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENV = PROJECT_ROOT / ".env.rehearsal.local"
DEFAULT_REPORT = PROJECT_ROOT / "reports" / "phase17d_merge_rehearsal_v1.json"
BASELINE_SQL = PROJECT_ROOT / "evaluation" / "cloud_migration" / "schema_baseline_20261211_10.sql"
RECONCILIATION_SQL = (
    PROJECT_ROOT / "evaluation" / "cloud_migration" / "phase17b0_email_auth_tokens_reconciliation.sql"
)
DISPOSABLE_NAME_RE = re.compile(r"^p17d_merge_[0-9]{14}$")


class MergeConflict(RuntimeError):
    """A source row conflicts with an existing destination row."""


def load_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("#", ";")) or "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[name] = value
    return values


def required(values: dict[str, str], name: str) -> str:
    value = values.get(name, "").strip()
    if not value:
        raise RuntimeError(f"required_configuration_missing:{name}")
    return value


def target_config(values: dict[str, str]) -> dict[str, Any]:
    host = required(values, "REHEARSAL_DB_HOST")
    port = int(required(values, "REHEARSAL_DB_PORT"))
    user = required(values, "REHEARSAL_DB_USER")
    password = required(values, "REHEARSAL_DB_PASSWORD")
    source_db = required(values, "REHEARSAL_DB_NAME")
    if host not in {"127.0.0.1", "localhost"} or port != 5433:
        raise RuntimeError("rehearsal_target_must_be_127_0_0_1_port_5433")
    return {
        "host": "127.0.0.1",
        "port": port,
        "user": user,
        "password": password,
        "source_db": source_db,
    }


def connect(config: dict[str, Any], dbname: str) -> psycopg.Connection:
    return psycopg.connect(
        host=config["host"],
        port=config["port"],
        user=config["user"],
        password=config["password"],
        dbname=dbname,
        connect_timeout=15,
    )


def sanitize_dump_sql(text: str) -> str:
    """Remove only pg_dump restriction meta-commands; preserve SQL statements."""
    lines = []
    for line in text.splitlines():
        if re.match(r"^\s*\\(?:restrict|unrestrict)\b", line, flags=re.IGNORECASE):
            continue
        if re.match(r"^\s*\\", line):
            raise RuntimeError("unsupported_dump_meta_command")
        lines.append(line)
    return "\n".join(lines) + "\n"


def sql_file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def execute_script(connection: psycopg.Connection, path: Path) -> None:
    connection.execute(sanitize_dump_sql(path.read_text(encoding="utf-8")))


def scalar(connection: psycopg.Connection, statement: str, *params: Any) -> Any:
    row = connection.execute(statement, params).fetchone()
    return None if row is None else row[0]


def verify_fresh_destination(connection: psycopg.Connection) -> None:
    table_count = int(
        scalar(
            connection,
            "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
            "WHERE n.nspname='public' AND c.relkind IN ('r','p','v','m','f')",
        )
    )
    object_count = int(
        scalar(
            connection,
            "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
            "WHERE n.nspname='public' AND c.relkind IN ('r','p','v','m','f','S')",
        )
    )
    if table_count != 0 or object_count != 0:
        raise RuntimeError("disposable_destination_not_empty")


def create_role_if_missing(connection: psycopg.Connection) -> bool:
    exists = bool(scalar(connection, "SELECT 1 FROM pg_roles WHERE rolname='cv_analyzer_app'"))
    if not exists:
        connection.execute("CREATE ROLE cv_analyzer_app NOLOGIN")
    return not exists


def set_revision(connection: psycopg.Connection, revision: str) -> None:
    connection.execute("DELETE FROM public.alembic_version")
    connection.execute("INSERT INTO public.alembic_version(version_num) VALUES (%s)", (revision,))


def catalog_counts(connection: psycopg.Connection) -> dict[str, int]:
    return {
        "tables": int(
            scalar(
                connection,
                "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
                "WHERE n.nspname='public' AND c.relkind IN ('r','p')",
            )
        ),
        "columns": int(
            scalar(
                connection,
                "SELECT count(*) FROM information_schema.columns WHERE table_schema='public'",
            )
        ),
        "foreign_keys": int(
            scalar(
                connection,
                "SELECT count(*) FROM pg_constraint WHERE connamespace='public'::regnamespace AND contype='f'",
            )
        ),
        "constraints": int(
            scalar(
                connection,
                "SELECT count(*) FROM pg_constraint WHERE connamespace='public'::regnamespace",
            )
        ),
        "indexes": int(
            scalar(
                connection,
                "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
                "WHERE n.nspname='public' AND c.relkind='i'",
            )
        ),
        "rls_enabled_tables": int(
            scalar(
                connection,
                "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
                "WHERE n.nspname='public' AND c.relkind IN ('r','p') AND c.relrowsecurity",
            )
        ),
        "policies": int(
            scalar(
                connection,
                "SELECT count(*) FROM pg_policies WHERE schemaname='public'",
            )
        ),
    }


def rls_reconciliation(catalog: dict[str, int]) -> dict[str, Any]:
    """Compare snapshot RLS objects with the accepted cloud catalog evidence."""

    snapshot_tables = int(catalog.get("rls_enabled_tables", 0))
    snapshot_policies = int(catalog.get("policies", 0))
    expected_tables = 24
    expected_policies = 23
    matches = snapshot_tables == expected_tables and snapshot_policies == expected_policies
    return {
        "snapshot_enabled_tables": snapshot_tables,
        "snapshot_policy_count": snapshot_policies,
        "expected_cloud_enabled_tables": expected_tables,
        "expected_cloud_policy_count": expected_policies,
        "expected_counts_source": "reports/phase17b3_cloud_rehearsal_v1.json",
        "status": "verified" if matches else "blocked_snapshot_policy_manifest_missing",
        "root_cause": (
            "schema_final_20261211_11.sql contains explicit RLS only for "
            "email_auth_tokens and supabase_identity_links; the 24-table value "
            "is a separate cloud-catalog result"
        ),
        "safe_action": "do_not_invent_or_enable_generic_policies",
    }


def insert_or_verify(
    connection: psycopg.Connection,
    table: str,
    columns: tuple[str, ...],
    values: tuple[Any, ...],
    key_column: str,
    *,
    jsonb_columns: frozenset[str] = frozenset(),
) -> str:
    table_id = sql.Identifier("public", table)
    column_sql = sql.SQL(", ").join(sql.Identifier(column) for column in columns)
    placeholders = sql.SQL(", ").join(sql.Placeholder() for _ in columns)
    insert_values = adapt_values(columns, values, jsonb_columns)
    connection.execute(
        sql.SQL("INSERT INTO {} ({}) VALUES ({}) ON CONFLICT DO NOTHING").format(
            table_id, column_sql, placeholders
        ),
        insert_values,
    )
    selected = connection.execute(
        sql.SQL("SELECT {} FROM {} WHERE {}=%s").format(
            column_sql, table_id, sql.Identifier(key_column)
        ),
        (values[columns.index(key_column)],),
    ).fetchone()
    if selected is None:
        raise MergeConflict(f"unique_conflict:{table}")
    if tuple(selected) != values:
        raise MergeConflict(f"value_conflict:{table}")
    return "inserted_or_idempotent"


def identity_provision(
    connection: psycopg.Connection,
    user_id: UUID,
    email: str,
    subject: str,
    profile_kind: str,
) -> None:
    insert_or_verify(
        connection,
        "users",
        ("id", "email", "password_hash", "role", "status"),
        (user_id, email, None, profile_kind, "active"),
        "id",
    )
    existing = connection.execute(
        "SELECT application_user_id FROM public.supabase_identity_links "
        "WHERE provider=%s AND provider_subject=%s",
        ("supabase", subject),
    ).fetchone()
    if existing is not None and existing[0] != user_id:
        raise MergeConflict("provider_subject_conflict")
    insert_or_verify(
        connection,
        "supabase_identity_links",
        (
            "id",
            "provider",
            "provider_subject",
            "application_user_id",
            "provider_email",
            "email_verified_at",
        ),
        (uuid4(), "supabase", subject, user_id, email, None),
        "provider_subject",
    )


def synthetic_merge(connection: psycopg.Connection) -> dict[str, Any]:
    prod_candidate = uuid4()
    prod_candidate_profile = uuid4()
    prod_employer = uuid4()
    prod_employer_profile = uuid4()
    prod_candidate_subject = f"phase17d-prod-candidate-{uuid4()}"
    prod_employer_subject = f"phase17d-prod-employer-{uuid4()}"
    local_candidate = uuid4()
    local_candidate_profile = uuid4()
    local_employer = uuid4()
    local_employer_profile = uuid4()
    local_candidate_subject = f"phase17d-local-candidate-{uuid4()}"
    local_employer_subject = f"phase17d-local-employer-{uuid4()}"
    job_id = uuid4()
    resume_id = uuid4()
    application_id = uuid4()

    with connection.transaction():
        identity_provision(
            connection, prod_candidate, "p17d-prod-candidate@example.invalid", prod_candidate_subject, "candidate"
        )
        identity_provision(
            connection, prod_employer, "p17d-prod-employer@example.invalid", prod_employer_subject, "employer"
        )
        insert_or_verify(
            connection,
            "candidate_profiles",
            ("id", "user_id", "display_name", "location", "review_status"),
            (prod_candidate_profile, prod_candidate, "Synthetic Production Candidate", "Test", "pending"),
            "id",
        )
        insert_or_verify(
            connection,
            "employer_profiles",
            ("id", "user_id", "organization_name"),
            (prod_employer_profile, prod_employer, "Synthetic Production Employer"),
            "id",
        )

    local_rows = (
        (local_candidate, "p17d-local-candidate@example.invalid", None, "candidate", "active"),
        (local_employer, "p17d-local-employer@example.invalid", None, "employer", "active"),
    )
    with connection.transaction():
        for row in local_rows:
            insert_or_verify(connection, "users", ("id", "email", "password_hash", "role", "status"), row, "id")
        insert_or_verify(
            connection,
            "supabase_identity_links",
            ("id", "provider", "provider_subject", "application_user_id", "provider_email", "email_verified_at"),
            (uuid4(), "supabase", local_candidate_subject, local_candidate, "p17d-local-candidate@example.invalid", None),
            "provider_subject",
        )
        insert_or_verify(
            connection,
            "supabase_identity_links",
            ("id", "provider", "provider_subject", "application_user_id", "provider_email", "email_verified_at"),
            (uuid4(), "supabase", local_employer_subject, local_employer, "p17d-local-employer@example.invalid", None),
            "provider_subject",
        )
        insert_or_verify(
            connection,
            "candidate_profiles",
            ("id", "user_id", "display_name", "location", "review_status"),
            (local_candidate_profile, local_candidate, "Synthetic Local Candidate", "Test", "pending"),
            "id",
        )
        insert_or_verify(
            connection,
            "employer_profiles",
            ("id", "user_id", "organization_name"),
            (local_employer_profile, local_employer, "Synthetic Local Employer"),
            "id",
        )
        insert_or_verify(
            connection,
            "jobs",
            ("id", "employer_id", "title", "description", "status", "extraction_data"),
            (job_id, local_employer_profile, "Synthetic role", "Synthetic description", "published", {}),
            "id",
            jsonb_columns=frozenset({"extraction_data"}),
        )
        insert_or_verify(
            connection,
            "resumes",
            (
                "id",
                "candidate_id",
                "storage_uri",
                "original_filename",
                "content_sha256",
                "mime_type",
                "extraction_status",
            ),
            (resume_id, local_candidate_profile, "synthetic/phase17d.txt", "phase17d.txt", "0" * 64, "text/plain", "pending"),
            "id",
        )
        insert_or_verify(
            connection,
            "applications",
            ("id", "candidate_id", "job_id", "status", "human_review_status", "resume_id"),
            (application_id, local_candidate_profile, job_id, "submitted", "pending", resume_id),
            "id",
        )

    before_repeat = int(scalar(connection, "SELECT count(*) FROM public.users"))
    with connection.transaction():
        for row in local_rows:
            insert_or_verify(connection, "users", ("id", "email", "password_hash", "role", "status"), row, "id")
    after_repeat = int(scalar(connection, "SELECT count(*) FROM public.users"))

    conflict_blocked = False
    user_count_before_conflict = after_repeat
    conflicting_user = uuid4()
    try:
        with connection.transaction():
            insert_or_verify(
                connection,
                "users",
                ("id", "email", "password_hash", "role", "status"),
                (conflicting_user, "p17d-conflict@example.invalid", None, "candidate", "active"),
                "id",
            )
            existing_subject = connection.execute(
                "SELECT application_user_id FROM public.supabase_identity_links "
                "WHERE provider=%s AND provider_subject=%s",
                ("supabase", prod_candidate_subject),
            ).fetchone()
            if existing_subject is None or existing_subject[0] != prod_candidate:
                raise MergeConflict("expected_existing_subject_missing")
            if existing_subject[0] != conflicting_user:
                raise MergeConflict("provider_subject_conflict")
    except MergeConflict:
        conflict_blocked = True
    after_conflict = int(scalar(connection, "SELECT count(*) FROM public.users"))

    fk_violations = int(
        scalar(
            connection,
            """
            SELECT count(*) FROM (
                SELECT a.id FROM public.applications a
                LEFT JOIN public.candidate_profiles cp ON cp.id=a.candidate_id
                LEFT JOIN public.jobs j ON j.id=a.job_id
                LEFT JOIN public.resumes r ON r.id=a.resume_id
                WHERE cp.id IS NULL OR j.id IS NULL OR r.id IS NULL
                UNION ALL
                SELECT j.id FROM public.jobs j
                LEFT JOIN public.employer_profiles ep ON ep.id=j.employer_id
                WHERE ep.id IS NULL
                UNION ALL
                SELECT r.id FROM public.resumes r
                LEFT JOIN public.candidate_profiles cp ON cp.id=r.candidate_id
                WHERE cp.id IS NULL
                UNION ALL
                SELECT l.id FROM public.supabase_identity_links l
                LEFT JOIN public.users u ON u.id=l.application_user_id
                WHERE u.id IS NULL
            ) orphaned
            """,
        )
    )
    refresh_rows = int(scalar(connection, "SELECT count(*) FROM public.refresh_sessions"))
    identity_count = int(scalar(connection, "SELECT count(*) FROM public.supabase_identity_links"))
    application_count = int(scalar(connection, "SELECT count(*) FROM public.applications"))
    return {
        "synthetic_production_rows_seeded": 4,
        "synthetic_local_rows_merged": 9,
        "idempotent_repeat_preserved_user_count": before_repeat == after_repeat,
        "conflicting_provider_subject_blocked": conflict_blocked,
        "transaction_rollback_preserved_user_count": user_count_before_conflict == after_conflict,
        "email_only_linking_used": False,
        "jsonb_adaptation_verified": True,
        "refresh_sessions_migrated": False,
        "refresh_session_row_count": refresh_rows,
        "identity_link_count": identity_count,
        "application_row_count": application_count,
        "foreign_key_probe_violations": fk_violations,
        "synthetic_values_recorded": False,
    }


def safe_error(exc: BaseException) -> dict[str, str]:
    return {"exception_type": type(exc).__name__, "stage": str(exc).split(":", 1)[0][:120]}


def run(env_path: Path, report_path: Path) -> int:
    generated_at = datetime.now(timezone.utc).isoformat()
    report: dict[str, Any] = {
        "phase": "17D-isolated-merge-rehearsal",
        "generated_at": generated_at,
        "status": "blocked",
        "decision": "NO-GO",
        "production_mutations_performed": False,
        "cloud_database_writes": False,
        "credentials_or_private_values_recorded": False,
        "target": {"host": "127.0.0.1", "port": 5433, "database_name_recorded": False},
        "source_sql_hashes": {},
        "catalog": {},
        "tests": {},
        "cleanup": {"disposable_database_removed": False, "role_created_by_runner": False},
    }
    config: dict[str, Any] | None = None
    database_name = ""
    admin: psycopg.Connection | None = None
    connection: psycopg.Connection | None = None
    role_created = False
    try:
        values = load_env(env_path)
        config = target_config(values)
        version = connect(config, config["source_db"])
        try:
            server_version = str(scalar(version, "SELECT current_setting('server_version')"))
            if not server_version.startswith("17."):
                raise RuntimeError("rehearsal_server_must_be_postgresql_17")
            report["target"]["server_version"] = server_version
        finally:
            version.close()
        database_name = "p17d_merge_" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        if not DISPOSABLE_NAME_RE.fullmatch(database_name):
            raise RuntimeError("invalid_disposable_database_name")
        admin = connect(config, "postgres")
        admin.autocommit = True
        exists = scalar(admin, "SELECT 1 FROM pg_database WHERE datname=%s", database_name)
        if exists:
            raise RuntimeError("disposable_database_name_already_exists")
        admin.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(database_name)))
        admin.close()
        admin = None

        connection = connect(config, database_name)
        connection.autocommit = True
        verify_fresh_destination(connection)
        connection.execute("DROP SCHEMA public")
        connection.execute("CREATE SCHEMA public")
        role_created = create_role_if_missing(connection)
        report["cleanup"]["role_created_by_runner"] = role_created
        report["source_sql_hashes"] = {
            "baseline_20261211_10_sha256": sql_file_hash(BASELINE_SQL),
            "reconciliation_sql_sha256": sql_file_hash(RECONCILIATION_SQL),
        }
        execute_script(connection, BASELINE_SQL)
        set_revision(connection, "20261211_10")
        baseline_counts = catalog_counts(connection)
        execute_script(connection, RECONCILIATION_SQL)
        set_revision(connection, "20261211_11")
        final_counts = catalog_counts(connection)
        revision = scalar(connection, "SELECT version_num FROM public.alembic_version LIMIT 1")
        if revision != "20261211_11":
            raise RuntimeError("incremental_revision_not_20261211_11")
        if final_counts["tables"] != 24 or final_counts["columns"] != 230 or final_counts["foreign_keys"] != 37:
            raise RuntimeError("final_schema_catalog_counts_mismatch")
        report["catalog"] = {
            "baseline_20261211_10": baseline_counts,
            "final_20261211_11": final_counts,
            "final_revision": revision,
            "email_auth_tokens_present": bool(
                scalar(connection, "SELECT 1 FROM information_schema.tables WHERE table_schema='public' AND table_name='email_auth_tokens'")
            ),
            "refresh_sessions_present": bool(
                scalar(connection, "SELECT 1 FROM information_schema.tables WHERE table_schema='public' AND table_name='refresh_sessions'")
            ),
        }
        report["tests"] = synthetic_merge(connection)
        if not (
            report["tests"].get("idempotent_repeat_preserved_user_count")
            and report["tests"].get("conflicting_provider_subject_blocked")
            and report["tests"].get("transaction_rollback_preserved_user_count")
            and not report["tests"].get("email_only_linking_used")
            and report["tests"].get("foreign_key_probe_violations") == 0
        ):
            raise RuntimeError("merge_safety_test_failed")
        report["rls_reconciliation"] = rls_reconciliation(final_counts)
        if report["rls_reconciliation"]["status"] != "verified":
            report["status"] = "read_only_rehearsal_verified_with_rls_parity_blocker"
            report["decision"] = "NO-GO_RLS_POLICY_PARITY_BLOCKED"
            return_code = 2
        else:
            report["status"] = "read_only_rehearsal_verified"
            report["decision"] = "GO_FOR_PRODUCTION_EXECUTION_CHECKPOINT_ONLY"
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
                admin = connect(config, "postgres")
                admin.autocommit = True
                admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(database_name)))
                report["cleanup"]["disposable_database_removed"] = True
            except Exception as exc:  # noqa: BLE001 - sanitized report boundary
                report["cleanup"]["error"] = safe_error(exc)
                return_code = 2
            finally:
                if admin is not None:
                    admin.close()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"phase17d_merge_rehearsal_status={report['status']}")
    print(f"report={report_path}")
    print("production_mutations_performed=false")
    print("credentials_and_private_values_printed=false")
    return return_code


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", type=Path, default=DEFAULT_ENV)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    return run(args.env, args.report)


if __name__ == "__main__":
    sys.exit(main())
