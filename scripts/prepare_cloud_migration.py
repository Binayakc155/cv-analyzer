"""Prepare a sanitized Supabase schema/security handoff from local PostgreSQL.

This script is intentionally local-only. It never connects to Supabase and it
does not copy application rows into the tracked handoff artifacts.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from sqlalchemy import inspect, text

from app.config import get_settings
from app.database.session import engine
from app import models  # noqa: F401 - registers ORM metadata
from app.database.session import Base


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKUP_ROOT = PROJECT_ROOT / ".tmp" / "phase16a1-backup"
CLOUD_ROOT = PROJECT_ROOT / "evaluation" / "cloud_migration"
REPORT_ROOT = PROJECT_ROOT / "reports"
APP_TABLES = sorted(Base.metadata.tables)


def _json_safe(value):
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _file_metadata(path: Path) -> dict[str, object]:
    return {"path": str(path.relative_to(PROJECT_ROOT)), "size_bytes": path.stat().st_size, "sha256": _sha256(path)}


def _pg_binary(name: str) -> str:
    discovered = shutil.which(name)
    if discovered:
        return discovered
    candidate = Path(r"C:\Program Files\PostgreSQL\19\bin") / f"{name}.exe"
    if candidate.exists():
        return str(candidate)
    raise RuntimeError(f"{name} executable was not found")


def _connection_target() -> tuple[str, dict[str, str]]:
    settings = get_settings()
    if settings.database_target not in {"local", "test"}:
        raise RuntimeError("Cloud preparation must run against a local database target")
    parsed = urlsplit(settings.database_url.replace("postgresql+psycopg", "postgresql", 1))
    if not parsed.hostname or parsed.hostname.lower() not in {"localhost", "127.0.0.1", "::1"}:
        raise RuntimeError("Cloud preparation requires a loopback PostgreSQL connection")
    if not parsed.username or not parsed.path:
        raise RuntimeError("The local DATABASE_URL is incomplete")
    base_url = f"postgresql://{parsed.username}@{parsed.hostname}:{parsed.port or 5432}/{parsed.path.lstrip('/')}"
    password = os.getenv("POSTGRES_APP_PASSWORD", "")
    if not password:
        raise RuntimeError("POSTGRES_APP_PASSWORD is not configured")
    child_env = os.environ.copy()
    child_env["PGPASSWORD"] = password
    return base_url, child_env


def _create_backup(base_url: str, child_env: dict[str, str]) -> dict[str, object]:
    BACKUP_ROOT.mkdir(parents=True, exist_ok=True)
    complete = BACKUP_ROOT / "cv_analyzer_complete_v1.dump"
    schema = BACKUP_ROOT / "cv_analyzer_schema_v1.sql"
    pg_dump = _pg_binary("pg_dump")
    commands = [
        [pg_dump, "--dbname", base_url, "--format=custom", "--no-owner", "--no-privileges", "--file", str(complete)],
        [pg_dump, "--dbname", base_url, "--schema-only", "--no-owner", "--no-privileges", "--no-comments", "--file", str(schema)],
    ]
    for command in commands:
        result = subprocess.run(command, env=child_env, capture_output=True, text=True, timeout=300)
        if result.returncode != 0:
            raise RuntimeError(f"pg_dump failed with return code {result.returncode}")

    pg_restore = _pg_binary("pg_restore")
    readable = subprocess.run([pg_restore, "--list", str(complete)], capture_output=True, text=True, timeout=120)
    if readable.returncode != 0:
        raise RuntimeError("pg_restore --list could not read the complete backup")

    manifest = {
        "phase": "16A-1",
        "database": urlsplit(base_url).path.lstrip("/"),
        "backup_directory": str(BACKUP_ROOT.relative_to(PROJECT_ROOT)),
        "files": [_file_metadata(complete), _file_metadata(schema)],
        "pg_restore_list_verified": True,
        "credentials_included": False,
        "personal_records_exported_to_ignored_local_backup": True,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    (BACKUP_ROOT / "backup_manifest_v1.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def _write_schema_snapshot(base_url: str, child_env: dict[str, str], alembic_head: str) -> dict[str, object]:
    CLOUD_ROOT.mkdir(parents=True, exist_ok=True)
    target = CLOUD_ROOT / "schema_v1.sql"
    pg_dump = _pg_binary("pg_dump")
    result = subprocess.run(
        [pg_dump, "--dbname", base_url, "--schema-only", "--no-owner", "--no-privileges", "--no-comments", "--file", str(target)],
        env=child_env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    if result.returncode != 0:
        raise RuntimeError(f"schema pg_dump failed with return code {result.returncode}")
    contents = target.read_text(encoding="utf-8")
    contents = "\n".join(line for line in contents.splitlines() if not line.startswith("\\restrict") and not line.startswith("\\unrestrict"))
    contents = contents.rstrip() + (
        "\n\n-- Phase 16A-1 handoff: schema-only snapshot from the verified local database.\n"
        "-- No application rows, user passwords, password hashes, resume contents, or credentials are included.\n"
        f"-- The snapshot corresponds to Alembic revision {alembic_head}.\n"
        "-- Apply only to the empty approved cloud project after independent review.\n"
        f"INSERT INTO public.alembic_version (version_num) VALUES ('{alembic_head}');\n"
    )
    target.write_text(contents + "\n", encoding="utf-8")
    return _file_metadata(target)


def _write_security_baseline() -> dict[str, object]:
    CLOUD_ROOT.mkdir(parents=True, exist_ok=True)
    target = CLOUD_ROOT / "security_v1.sql"
    sql = """-- CV Analyzer AI Phase 16A-1 security baseline (approval-gated; not executed by Codex).
--
-- This script contains no passwords, API keys, JWTs, user records, resume data,
-- CREATE ROLE ... PASSWORD statements, or Supabase service keys.
-- Execute only as the approved database owner after the cloud role and RLS
-- transaction-context design have been reviewed. The application currently
-- enforces authorization in FastAPI; these deny-by-default Data API controls
-- must not be replaced with permissive policies merely to restore access.

BEGIN;

-- The FastAPI backend is the only intended application data access path during
-- this migration. Do not expose private tables through anon/authenticated roles.
REVOKE ALL PRIVILEGES ON SCHEMA public FROM PUBLIC;
REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA public FROM PUBLIC;
REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC;
REVOKE ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public FROM PUBLIC;

DO $phase16a1$
DECLARE
    role_name text;
BEGIN
    FOREACH role_name IN ARRAY ARRAY['anon', 'authenticated'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = role_name) THEN
            EXECUTE format('REVOKE ALL PRIVILEGES ON SCHEMA public FROM %I', role_name);
            EXECUTE format('REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA public FROM %I', role_name);
            EXECUTE format('REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public FROM %I', role_name);
            EXECUTE format('REVOKE ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public FROM %I', role_name);
        END IF;
    END LOOP;
END
$phase16a1$;

-- Prevent future objects created by this schema owner from inheriting public or
-- Data API access. Explicit runtime grants are intentionally deferred.
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL PRIVILEGES ON TABLES FROM PUBLIC;
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL PRIVILEGES ON SEQUENCES FROM PUBLIC;
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL PRIVILEGES ON FUNCTIONS FROM PUBLIC;

DO $phase16a1_rls$
DECLARE
    table_name text;
BEGIN
    FOR table_name IN
        SELECT tablename
        FROM pg_catalog.pg_tables
        WHERE schemaname = 'public'
          AND tablename <> 'alembic_version'
    LOOP
        EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', table_name);
    END LOOP;
END
$phase16a1_rls$;

-- No policies are created here. Until a future phase maps the application's
-- authenticated identity into transaction-local claims and tests every policy,
-- RLS is intentionally deny-by-default for Data API roles. Do not grant
-- BYPASSRLS to the runtime role and never expose a service key in the browser.

COMMIT;
"""
    target.write_text(sql, encoding="utf-8")
    return _file_metadata(target)


def _inventory_and_reports(alembic_head: str, backup: dict[str, object], schema_file: dict[str, object], security_file: dict[str, object]) -> None:
    inspector = inspect(engine)
    with engine.connect() as connection:
        server_version = connection.execute(text("select current_setting('server_version')")).scalar_one()
        server_version_num = connection.execute(text("select current_setting('server_version_num')")).scalar_one()
        database_name = connection.execute(text("select current_database()")) .scalar_one()
        database_user = connection.execute(text("select current_user")) .scalar_one()
        database_size = connection.execute(text("select pg_database_size(current_database())")).scalar_one()
        current_revision = connection.execute(text("select version_num from alembic_version limit 1")).scalar_one_or_none()
        schemas = connection.execute(text("select schema_name from information_schema.schemata where schema_name not in ('pg_catalog','information_schema') order by schema_name")).scalars().all()
        extensions = connection.execute(text("select extname, extversion from pg_extension order by extname")).all()
        enum_types = connection.execute(text("select n.nspname, t.typname from pg_type t join pg_namespace n on n.oid=t.typnamespace where t.typtype='e' order by n.nspname, t.typname")).all()
        rls = connection.execute(text("select c.relname, c.relrowsecurity, c.relforcerowsecurity from pg_catalog.pg_class c join pg_catalog.pg_namespace n on n.oid = c.relnamespace where n.nspname='public' and c.relkind='r' order by c.relname")).all()
        policies = connection.execute(text("select schemaname, tablename, policyname, permissive, roles, cmd from pg_policies where schemaname='public' order by tablename, policyname")).all()
        application_tables = [name for name in inspector.get_table_names(schema="public") if name != "alembic_version"]
        tables = []
        for table in application_tables:
            quoted = inspector.bind.dialect.identifier_preparer.quote(table)
            row_count = connection.execute(text(f"select count(*) from public.{quoted}")).scalar_one()
            tables.append(
                {
                    "name": table,
                    "row_count": row_count,
                    "columns": [
                        {"name": col["name"], "type": str(col["type"]), "nullable": col["nullable"], "default": col.get("default")}
                        for col in inspector.get_columns(table, schema="public")
                    ],
                    "primary_key": inspector.get_pk_constraint(table, schema="public"),
                    "foreign_keys": inspector.get_foreign_keys(table, schema="public"),
                    "unique_constraints": inspector.get_unique_constraints(table, schema="public"),
                    "indexes": inspector.get_indexes(table, schema="public"),
                    "check_constraints": inspector.get_check_constraints(table, schema="public"),
                }
            )

    actual_tables = set(inspector.get_table_names(schema="public")) - {"alembic_version"}
    metadata_tables = set(Base.metadata.tables)
    column_differences = {}
    for table in sorted(actual_tables & metadata_tables):
        actual_columns = {column["name"] for column in inspector.get_columns(table, schema="public")}
        metadata_columns = set(Base.metadata.tables[table].columns.keys())
        if actual_columns != metadata_columns:
            column_differences[table] = {"missing_in_database": sorted(metadata_columns - actual_columns), "extra_in_database": sorted(actual_columns - metadata_columns)}

    inventory = {
        "phase": "16A-1",
        "source": "verified local PostgreSQL database",
        "database_name": database_name,
        "database_user": database_user,
        "server_version": server_version,
        "server_version_num": server_version_num,
        "database_size_bytes": database_size,
        "alembic_revision": current_revision,
        "metadata_revision_under_preparation": alembic_head,
        "application_table_count": len(application_tables),
        "application_tables": tables,
        "schemas": schemas,
        "extensions": [{"name": name, "version": version} for name, version in extensions],
        "enum_types": [{"schema": schema, "name": name} for schema, name in enum_types],
        "rls": [{"table": table, "enabled": enabled, "forced": forced} for table, enabled, forced in rls],
        "policies": [{"schema": schema, "table": table, "name": name, "permissive": permissive, "roles": roles, "command": command} for schema, table, name, permissive, roles, command in policies],
        "metadata_comparison": {"metadata_table_count": len(metadata_tables), "missing_tables": sorted(metadata_tables - actual_tables), "extra_tables": sorted(actual_tables - metadata_tables), "column_differences": column_differences},
        "contains_application_rows": any(table["row_count"] > 0 for table in tables),
        "password_hash_values_exported": False,
        "resume_content_exported": False,
    }
    (REPORT_ROOT / "cloud_schema_inventory_v1.json").write_text(json.dumps(_json_safe(inventory), indent=2) + "\n", encoding="utf-8")

    offline = subprocess.run([str(PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"), "-m", "alembic", "upgrade", "head", "--sql"], env={**os.environ, "DATABASE_URL": get_settings().database_url}, capture_output=True, text=True, timeout=180)
    offline_sql = offline.stdout
    duplicate_adds = []
    for table, column in re.findall(r"ALTER TABLE\s+(\w+)\s+ADD COLUMN\s+(\w+)", offline_sql, flags=re.IGNORECASE):
        if table in Base.metadata.tables and column in Base.metadata.tables[table].columns:
            duplicate_adds.append({"table": table, "column": column})
    (BACKUP_ROOT / "alembic_upgrade_head.sql").write_text(offline_sql, encoding="utf-8")
    (BACKUP_ROOT / "alembic_upgrade_head.stderr.txt").write_text(offline.stderr, encoding="utf-8")

    preparation = {
        "phase": "16A-1",
        "status": "preparation_complete_with_blockers",
        "cloud_mutations_performed": False,
        "supabase_target": {"project_name": "cv-analyzer-ai", "project_ref": "webmgxidfqqiviconzhg", "region": "Tokyo, Japan", "postgresql_version": "17.12", "cloud_state": "provided_by_user_and_not_reverified_by_Codex"},
        "local_database": {"database": database_name, "user": database_user, "postgresql_version": server_version, "database_size_bytes": database_size, "application_table_count": len(application_tables), "alembic_revision": current_revision, "alembic_head": alembic_head},
        "compatibility": {"sql_features": ["UUID", "JSONB", "timestamp with time zone", "standard foreign keys/indexes/constraints"], "local_extension_inventory": [{"name": name, "version": version} for name, version in extensions], "local_enum_count": len(enum_types), "likely_postgresql_17_compatible": True, "qualification": "static analysis only; target-side execution remains required", "connection_recommendation": "direct TLS PostgreSQL for long-lived FastAPI plus application-side bounded pool; shared session pooler is the IPv4 fallback; do not use transaction pooling until Psycopg prepared statements are explicitly disabled"},
        "migration_history": {"offline_generation_returncode": offline.returncode, "fresh_database_duplicate_column_operations": duplicate_adds, "fresh_database_upgrade_safe": not duplicate_adds and offline.returncode == 0, "blocker": "The initial Alembic revision creates current ORM metadata, then later revisions add columns that are already present on a clean database." if duplicate_adds else None},
        "backup": backup,
        "handoff_files": {"schema_sql": schema_file, "security_sql": security_file},
        "security_architecture": {"backend_role": "cv_analyzer_app or a separately provisioned least-privilege runtime role", "migration_role": "separate controlled migration identity; no password is stored in repository", "data_api": "revoke anon/authenticated/public table access; do not expose private tables through the Data API", "rls": "enable on application tables; author and test identity-aware policies only after the app-to-RLS transaction context is approved", "service_role": "never expose to frontend or browser"},
        "data_migration_scope": {"initial_scope": "schema only plus approved fictional/reference records", "excluded": ["real resumes", "personal information", "existing user accounts", "password hashes", "resume binaries", "model artifacts"], "authentication": "deferred to Phase 16B"},
        "verification": {"schema_inventory_metadata_match": not column_differences and actual_tables == metadata_tables, "backup_pg_restore_list": bool(backup.get("pg_restore_list_verified")), "cloud_target_connection_tested": False},
        "blockers": ["Clean-database Alembic history requires a separately approved repair or snapshot strategy before cloud migration.", "Local PostgreSQL 19 is newer than the Supabase PostgreSQL 17.12 target; static compatibility is favorable, but target-side execution is not verified.", "Cloud runtime role, TLS CA path, grants, and RLS identity context are not provisioned or tested in this preparation phase."],
        "next_phase_gate": "Phase 16A-2 may begin only after review of schema_v1.sql, security_v1.sql, the migration-history blocker, cloud role strategy, and a non-production target execution plan.",
    }
    (REPORT_ROOT / "cloud_database_preparation_v1.json").write_text(json.dumps(_json_safe(preparation), indent=2) + "\n", encoding="utf-8")

    backup_report = {"phase": "16A-1", "verification_status": "passed", "backup_directory": str(BACKUP_ROOT.relative_to(PROJECT_ROOT)), "files": backup["files"], "pg_restore_list_verified": backup["pg_restore_list_verified"], "restore_execution": "not performed; no existing database was reset or overwritten", "restoration_instructions": ["Provision an empty isolated PostgreSQL database with the scoped restore role.", "Use pg_restore --clean only on that disposable database after explicit approval.", "Run pg_restore --no-owner --no-privileges --dbname=<isolated-db> cv_analyzer_complete_v1.dump.", "Run Alembic current and application integration checks before any cutover."], "credentials_included": False, "personal_data_handling": "complete dump remains under ignored .tmp and was not copied to tracked or cloud files."}
    (REPORT_ROOT / "local_database_backup_verification_v1.json").write_text(json.dumps(_json_safe(backup_report), indent=2) + "\n", encoding="utf-8")


def main() -> None:
    if engine is None:
        raise SystemExit("Local database engine is unavailable")
    base_url, child_env = _connection_target()
    with engine.connect() as connection:
        alembic_head = connection.execute(text("select version_num from alembic_version limit 1")).scalar_one()
    backup = _create_backup(base_url, child_env)
    schema_file = _write_schema_snapshot(base_url, child_env, alembic_head)
    security_file = _write_security_baseline()
    _inventory_and_reports(alembic_head, backup, schema_file, security_file)
    print(json.dumps({"status": "created", "schema": schema_file, "security": security_file, "reports": ["reports/cloud_database_preparation_v1.json", "reports/cloud_schema_inventory_v1.json", "reports/local_database_backup_verification_v1.json"]}, indent=2))


if __name__ == "__main__":
    main()
