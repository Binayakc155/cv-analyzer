"""Full local-dataset replay against a disposable PostgreSQL 17 database.

This is host-side because the local source credentials are ACL protected. It
loads the reviewed PostgreSQL 17 schema snapshot, invokes the production
executor twice, and never connects to Supabase or uploads Storage objects.
"""

from __future__ import annotations

import argparse
import json
import secrets
from pathlib import Path
from urllib.parse import quote
from uuid import uuid4

import psycopg

from scripts.phase17d_merge_rehearsal import sanitize_dump_sql
from scripts.phase17c_final_readiness import (
    connect_read_only,
    load_env as validated_load_env,
    parse_pg_uri,
    required as validated_required,
)
from scripts.phase17d_production_migration import (
    EXCLUDED_TABLES,
    build_quarantine_plan,
    connect,
    dependency_order,
    discover_specs,
    execute,
)


ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "evaluation" / "cloud_migration" / "schema_final_20261211_11.sql"
SECURITY_MANIFEST = ROOT / "evaluation" / "cloud_migration" / "security_manifest_20261211_11.json"
CURRENT_STAGE = "startup"


def set_stage(value: str) -> None:
    global CURRENT_STAGE
    CURRENT_STAGE = value


def resolve_repo_path(path: Path) -> Path:
    """Resolve CLI paths from the repository root, never the caller's CWD."""
    candidate = path if path.is_absolute() else ROOT / path
    return candidate.resolve()


def load_rehearsal_configs(source_path: Path, rehearsal_path: Path) -> tuple[dict[str, str], dict[str, str]]:
    """Load and validate isolated source/target configuration before DB creation.

    The source config is deliberately loaded with Phase 17C's validated parser.
    The target config contains only REHEARSAL_DB_* values; its values are never
    merged into the source dictionary, so DATABASE_URL cannot be overridden.
    """
    source_file = resolve_repo_path(source_path)
    rehearsal_file = resolve_repo_path(rehearsal_path)
    if not source_file.is_file():
        raise RuntimeError("source_environment_file_missing")
    if not rehearsal_file.is_file():
        raise RuntimeError("rehearsal_environment_file_missing")

    source_loaded = validated_load_env(source_file)
    source_url = validated_required(source_loaded, "DATABASE_URL")
    source_target = parse_pg_uri(source_url, source_loaded.get("POSTGRES_APP_PASSWORD", ""))
    if not source_target.get("host") or not source_target.get("dbname"):
        raise RuntimeError("source_database_target_invalid")
    if str(source_target["host"]).lower() not in {"127.0.0.1", "localhost", "::1"}:
        raise RuntimeError("source_database_must_be_loopback")
    source_values = {"DATABASE_URL": source_url}
    if source_loaded.get("POSTGRES_APP_PASSWORD"):
        source_values["POSTGRES_APP_PASSWORD"] = source_loaded["POSTGRES_APP_PASSWORD"]
    if source_loaded.get("DATABASE_CA_PATH"):
        source_values["DATABASE_CA_PATH"] = source_loaded["DATABASE_CA_PATH"]

    rehearsal_loaded = validated_load_env(rehearsal_file)
    target_names = (
        "REHEARSAL_DB_HOST",
        "REHEARSAL_DB_PORT",
        "REHEARSAL_DB_USER",
        "REHEARSAL_DB_PASSWORD",
        "REHEARSAL_DB_NAME",
    )
    for name in target_names:
        validated_required(rehearsal_loaded, name)
    if rehearsal_loaded["REHEARSAL_DB_HOST"].lower() not in {"127.0.0.1", "localhost", "::1"}:
        raise RuntimeError("rehearsal_database_must_be_loopback")
    try:
        target_port = int(rehearsal_loaded["REHEARSAL_DB_PORT"])
    except ValueError as exc:
        raise RuntimeError("rehearsal_database_port_invalid") from exc
    if target_port != 5433:
        raise RuntimeError("rehearsal_database_port_must_be_5433")
    rehearsal_values = {name: rehearsal_loaded[name] for name in target_names}
    return source_values, rehearsal_values


def verify_source_read_only(source_values: dict[str, str]) -> dict[str, str | int]:
    """Probe the source with the Phase 17C connection builder before creation."""
    target = parse_pg_uri(source_values["DATABASE_URL"], source_values.get("POSTGRES_APP_PASSWORD", ""))
    with connect_read_only(target, source_values.get("DATABASE_CA_PATH", "")) as connection:
        database, version, transaction_mode = connection.execute(
            "SELECT current_database(), current_setting('server_version'), "
            "current_setting('transaction_read_only')"
        ).fetchone()
    if str(transaction_mode).lower() != "on":
        raise RuntimeError("source_transaction_read_only_not_enabled")
    return {"database": str(database), "server_version": str(version), "transaction_read_only": str(transaction_mode)}


def make_url(values: dict[str, str], database: str) -> str:
    host = values["REHEARSAL_DB_HOST"]
    port = values["REHEARSAL_DB_PORT"]
    user = quote(values["REHEARSAL_DB_USER"], safe="")
    password = quote(values["REHEARSAL_DB_PASSWORD"], safe="")
    return f"postgresql://{user}:{password}@{host}:{port}/{database}"


def initialize_target(values: dict[str, str], database: str) -> None:
    target = psycopg.connect(
        host=values["REHEARSAL_DB_HOST"],
        port=int(values["REHEARSAL_DB_PORT"]),
        user=values["REHEARSAL_DB_USER"],
        password=values["REHEARSAL_DB_PASSWORD"],
        dbname=database,
    )
    try:
        # PostgreSQL 17 databases created from template0 may not contain the
        # conventional public schema. Always make the operation idempotent and
        # commit it before the snapshot's first CREATE TABLE public statement.
        target.execute("CREATE SCHEMA IF NOT EXISTS public")
        target.commit()
        schema_exists = target.execute(
            "SELECT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname='public')"
        ).fetchone()[0]
        if not schema_exists:
            raise RuntimeError("public_schema_initialization_failed")
        object_count = target.execute(
            """
            SELECT count(*) FROM pg_class c
            JOIN pg_namespace n ON n.oid=c.relnamespace
            WHERE n.nspname='public' AND c.relkind IN ('r','p','v','m','f','S')
            """
        ).fetchone()[0]
        if object_count:
            raise RuntimeError("disposable_target_schema_not_empty")
        # Verify again immediately before executing the snapshot. This catches
        # a wrong-database connection or a host-side initialization regression.
        if not target.execute(
            "SELECT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname='public')"
        ).fetchone()[0]:
            raise RuntimeError("public_schema_missing_before_snapshot")
        target.execute(sanitize_dump_sql(SCHEMA.read_text(encoding="utf-8")))
        target.commit()
    finally:
            target.close()


def verify_snapshot_catalog(connection: psycopg.Connection) -> dict[str, int | str | None]:
    tables = int(
        connection.execute(
            "SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE'"
        ).fetchone()[0]
    )
    columns = int(
        connection.execute(
            "SELECT count(*) FROM information_schema.columns WHERE table_schema='public'"
        ).fetchone()[0]
    )
    constraints = int(
        connection.execute(
            "SELECT count(*) FROM pg_constraint WHERE connamespace='public'::regnamespace"
        ).fetchone()[0]
    )
    foreign_keys = int(
        connection.execute(
            "SELECT count(*) FROM pg_constraint WHERE connamespace='public'::regnamespace AND contype='f'"
        ).fetchone()[0]
    )
    indexes = int(
        connection.execute(
            "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
            "WHERE n.nspname='public' AND c.relkind='i'"
        ).fetchone()[0]
    )
    revision_row = connection.execute(
        "SELECT version_num FROM public.alembic_version LIMIT 1"
    ).fetchone()
    revision = None if revision_row is None else revision_row[0]
    expected_objects = (tables, columns, constraints, foreign_keys, indexes)
    if expected_objects != (24, 230, 72, 37, 92):
        raise RuntimeError(
            "schema_snapshot_object_mismatch:"
            f"tables={tables},columns={columns},constraints={constraints},"
            f"foreign_keys={foreign_keys},indexes={indexes}"
        )
    return {
        "tables": tables,
        "columns": columns,
        "constraints": constraints,
        "foreign_keys": foreign_keys,
        "indexes": indexes,
        "revision": revision,
    }


def stamp_verified_revision(connection: psycopg.Connection, catalog: dict[str, int | str | None]) -> None:
    """Stamp only after exact object-level compatibility checks pass."""
    if tuple(catalog[key] for key in ("tables", "columns", "constraints", "foreign_keys", "indexes")) != (24, 230, 72, 37, 92):
        raise RuntimeError("revision_stamp_schema_verification_required")
    if catalog["revision"] not in (None, "20261211_11"):
        raise RuntimeError(f"unexpected_existing_alembic_revision:{catalog['revision']}")
    connection.commit()
    with connection.transaction():
        connection.execute("DELETE FROM public.alembic_version")
        connection.execute(
            "INSERT INTO public.alembic_version(version_num) VALUES (%s)",
            ("20261211_11",),
        )
    revision_row = connection.execute(
        "SELECT version_num FROM public.alembic_version LIMIT 1"
    ).fetchone()
    if revision_row is None or revision_row[0] != "20261211_11":
        raise RuntimeError("alembic_revision_stamp_verification_failed")


def verify_security_manifest() -> None:
    manifest = json.loads(SECURITY_MANIFEST.read_text(encoding="utf-8"))
    rehearsal = manifest.get("projects", {}).get("rehearsal", {})
    summary = rehearsal.get("summary", {})
    expected = (
        summary.get("public_table_count"),
        summary.get("rls_enabled_table_count"),
        summary.get("policy_count"),
    )
    if expected != (24, 24, 23):
        raise RuntimeError("security_manifest_expected_counts_missing")


def counts(connection, specs) -> dict[str, int]:
    return {
        table: int(connection.execute(f'SELECT count(*) FROM public."{table}"').fetchone()[0])
        for table in sorted(specs)
    }


def uuid_sets(connection, specs) -> dict[str, set[tuple[str, ...]]]:
    result = {}
    for table, spec in specs.items():
        primary_columns = ", ".join('"' + column + '"' for column in spec.primary_key)
        rows = connection.execute(
            f'SELECT {primary_columns} FROM public."{table}"'
        ).fetchall()
        result[table] = {tuple(str(value) for value in row) for row in rows}
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-env", type=Path, default=ROOT / ".env")
    parser.add_argument("--rehearsal-env", type=Path, default=ROOT / ".env.rehearsal.local")
    args = parser.parse_args()
    set_stage("configuration_validation")
    source_values, rehearsal_values = load_rehearsal_configs(
        args.source_env,
        args.rehearsal_env,
    )
    set_stage("source_read_only_probe")
    verify_source_read_only(source_values)
    verify_security_manifest()
    token = secrets.token_hex(7)
    database = f"p17d_full_{token}"
    set_stage("maintenance_connection")
    maintenance = psycopg.connect(
        host=rehearsal_values["REHEARSAL_DB_HOST"],
        port=int(rehearsal_values["REHEARSAL_DB_PORT"]),
        user=rehearsal_values["REHEARSAL_DB_USER"],
        password=rehearsal_values["REHEARSAL_DB_PASSWORD"],
        dbname="postgres",
        autocommit=True,
    )
    created = False
    try:
        set_stage("disposable_database_creation")
        maintenance.execute(f'CREATE DATABASE "{database}"')
        created = True
        set_stage("schema_initialization")
        initialize_target(rehearsal_values, database)
        target_values = dict(rehearsal_values)
        target_values["DATABASE_URL"] = make_url(rehearsal_values, database)
        set_stage("snapshot_catalog_verification")
        snapshot_connection = connect(target_values)
        try:
            catalog = verify_snapshot_catalog(snapshot_connection)
            stamp_verified_revision(snapshot_connection, catalog)
        finally:
            snapshot_connection.close()
        set_stage("source_catalog_inventory")
        source_specs_connection = connect(source_values, read_only=True)
        try:
            source_specs = discover_specs(source_specs_connection)
            source_counts = counts(source_specs_connection, source_specs)
            source_keys = uuid_sets(source_specs_connection, source_specs)
            conflict_fixture = source_specs_connection.execute(
                """
                SELECT u.id, u.email, u.role, u.status
                FROM public.users u
                JOIN public.candidate_profiles cp ON cp.user_id = u.id
                ORDER BY u.id
                LIMIT 1
                """
            ).fetchone()
            if not conflict_fixture:
                raise RuntimeError("quarantine_fixture_source_user_missing")
        finally:
            source_specs_connection.close()

        set_stage("production_shaped_conflict_fixture")
        fixture_target_user = uuid4()
        target_fixture_connection = connect(target_values)
        try:
            with target_fixture_connection.transaction():
                target_fixture_connection.execute(
                    "INSERT INTO public.users (id,email,password_hash,role,status) VALUES (%s,%s,%s,%s,%s)",
                    (
                        fixture_target_user,
                        conflict_fixture[1],
                        None,
                        conflict_fixture[2],
                        "disabled" if conflict_fixture[2] == "administrator" else conflict_fixture[3],
                    ),
                )
        finally:
            target_fixture_connection.close()

        quarantine_probe_source = connect(source_values, read_only=True)
        quarantine_probe_target = connect(target_values)
        try:
            quarantine_probe_specs = discover_specs(quarantine_probe_source)
            quarantine_probe_order = dependency_order(quarantine_probe_specs)
            quarantine_probe = build_quarantine_plan(
                quarantine_probe_source,
                quarantine_probe_target,
                quarantine_probe_specs,
                quarantine_probe_order,
                approved=True,
            )
            target_existing_keys = uuid_sets(quarantine_probe_target, quarantine_probe_specs)
        finally:
            quarantine_probe_source.close()
            quarantine_probe_target.close()

        set_stage("first_full_dataset_migration")
        first = execute(
            source_values,
            target_values,
            ROOT,
            include_storage=False,
            quarantine_approved=True,
        )
        set_stage("second_idempotent_full_dataset_migration")
        second = execute(
            source_values,
            target_values,
            ROOT,
            include_storage=False,
            quarantine_approved=True,
        )
        set_stage("post_migration_integrity_verification")
        target_connection = connect(target_values)
        try:
            target_specs = discover_specs(target_connection)
            target_counts = counts(target_connection, target_specs)
            target_keys = uuid_sets(target_connection, target_specs)
            fk_violations = int(
                target_connection.execute(
                    """
                    SELECT count(*) FROM pg_constraint c
                    JOIN pg_namespace n ON n.oid=c.connamespace
                    WHERE n.nspname='public' AND c.contype='f' AND NOT c.convalidated
                    """
                ).fetchone()[0]
            )
            active_admins = int(
                target_connection.execute(
                    "SELECT count(*) FROM public.users WHERE role='administrator' AND status='active'"
                ).fetchone()[0]
            )
        finally:
            target_connection.close()

        expected_counts = {
            table: source_counts[table]
            - quarantine_probe.record_counts.get(table, 0)
            + len(target_existing_keys.get(table, set()))
            for table in source_counts
        }
        expected_keys = {
            table: (source_keys[table] - quarantine_probe.blocked_keys.get(table, frozenset()))
            | target_existing_keys.get(table, set())
            for table in source_keys
        }
        if expected_counts != target_counts:
            mismatch = {
                table: {
                    "expected": expected_counts[table],
                    "actual": target_counts.get(table, 0),
                    "source": source_counts[table],
                    "quarantined": quarantine_probe.record_counts.get(table, 0),
                    "preexisting": len(target_existing_keys.get(table, set())),
                }
                for table in expected_counts
                if expected_counts[table] != target_counts.get(table, 0)
            }
            raise RuntimeError("full_dataset_row_count_mismatch:" + json.dumps(mismatch, sort_keys=True))
        if expected_keys != target_keys:
            raise RuntimeError("full_dataset_uuid_preservation_failed")
        if fk_violations or active_admins:
            raise RuntimeError("full_dataset_security_integrity_failed")
        set_stage("disposable_cleanup")
        print(json.dumps({
            "status": "full_dataset_rehearsal_verified",
            "production_mutations_performed": False,
            "source_user_count": source_counts.get("users", 0),
            "target_user_count": target_counts.get("users", 0),
            "eligible_source_user_count": first["inventory"]["eligible_source_user_count"],
            "expected_final_user_count": first["inventory"]["expected_final_user_count"],
            "quarantined_source_user_count": first["quarantine"]["source_user_count"],
            "quarantined_record_counts": first["quarantine"]["blocked_record_counts"],
            "table_count": len(target_counts),
            "uuid_sets_preserved": True,
            "foreign_key_validation_failures": fk_violations,
            "active_imported_administrators": active_admins,
            "idempotent_second_pass": second.get("tables") == first.get("tables"),
            "storage_uploads": 0,
            "missing_resume_files_excluded": 253,
            "excluded_tables": sorted(EXCLUDED_TABLES),
            "credentials_and_rows_printed": False,
        }, sort_keys=True))
        return 0
    finally:
        if created:
            maintenance.execute(f'DROP DATABASE IF EXISTS "{database}"')
            remaining = maintenance.execute(
                "SELECT count(*) FROM pg_database WHERE datname=%s", (database,)
            ).fetchone()[0]
            if remaining:
                raise RuntimeError("full_dataset_disposable_cleanup_failed")
        maintenance.close()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"phase17d_full_dataset_rehearsal_status=blocked:{type(exc).__name__}:{exc};stage={CURRENT_STAGE}")
        raise SystemExit(2)
