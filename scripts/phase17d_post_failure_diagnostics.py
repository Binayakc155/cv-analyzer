"""Read-only diagnostics for a failed production migration attempt.

This module deliberately performs no writes. It reuses the Phase 17C
connection parser and read-only transaction helper, reports only aggregate
counts/catalog metadata, and never emits credentials, row values, emails or
object paths.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from psycopg import sql

from scripts.phase17c_final_readiness import (
    PROJECT_REF,
    auth_admin_users,
    connect_read_only,
    load_env,
    production_connection_config,
)
from scripts.phase17d_storage_reconciliation import source_database_config
from scripts.phase17d_storage_reconciliation import _list_objects, _request
from scripts.phase17d_production_migration import merge_missing_env_values, required


def _table_counts(connection) -> dict[str, int]:
    names = connection.execute(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema='public' AND table_type='BASE TABLE'
        ORDER BY table_name
        """
    ).fetchall()
    result: dict[str, int] = {}
    for (name,) in names:
        result[str(name)] = int(
            connection.execute(
                sql.SQL("SELECT count(*) FROM public.{}").format(sql.Identifier(str(name)))
            ).fetchone()[0]
        )
    return result


def _nan_columns(connection) -> dict[str, dict[str, int]]:
    columns = connection.execute(
        """
        SELECT table_name, column_name
        FROM information_schema.columns
        WHERE table_schema='public' AND data_type IN ('double precision', 'real')
        ORDER BY table_name, ordinal_position
        """
    ).fetchall()
    result: dict[str, dict[str, int]] = {}
    for table, column in columns:
        count = int(
            connection.execute(
                sql.SQL("SELECT count(*) FROM public.{} WHERE {} != {}").format(
                    sql.Identifier(str(table)),
                    sql.Identifier(str(column)),
                    sql.Identifier(str(column)),
                )
            ).fetchone()[0]
        )
        # PostgreSQL does not consider NaN unequal to itself in the SQL
        # predicate above. Use the explicit text form for a count that is
        # safe to report and does not expose values.
        nan_count = int(
            connection.execute(
                sql.SQL("SELECT count(*) FROM public.{} WHERE {}::text = 'NaN'").format(
                    sql.Identifier(str(table)), sql.Identifier(str(column))
                )
            ).fetchone()[0]
        )
        if nan_count:
            result.setdefault(str(table), {})[str(column)] = nan_count
    return result


def _table_catalog(connection, table: str) -> dict[str, Any]:
    constraints = connection.execute(
        """
        SELECT conname, contype, pg_get_constraintdef(oid, true)
        FROM pg_constraint
        WHERE connamespace='public'::regnamespace
          AND conrelid = to_regclass(%s)
        ORDER BY conname
        """,
        (f"public.{table}",),
    ).fetchall()
    indexes = connection.execute(
        """
        SELECT indexname, indexdef
        FROM pg_indexes
        WHERE schemaname='public' AND tablename=%s
        ORDER BY indexname
        """,
        (table,),
    ).fetchall()
    triggers = connection.execute(
        """
        SELECT tgname, pg_get_triggerdef(oid, true)
        FROM pg_trigger
        WHERE tgrelid=to_regclass(%s) AND NOT tgisinternal
        ORDER BY tgname
        """,
        (f"public.{table}",),
    ).fetchall()
    return {
        "constraints": [
            {"name": str(name), "type": str(kind), "definition": str(definition)}
            for name, kind, definition in constraints
        ],
        "indexes": [
            {"name": str(name), "definition": str(definition)}
            for name, definition in indexes
        ],
        "triggers": [
            {"name": str(name), "definition": str(definition)}
            for name, definition in triggers
        ],
    }


def _database_state(connection) -> dict[str, Any]:
    current_user = str(connection.execute("SELECT current_user").fetchone()[0])
    rls = connection.execute(
        """
        SELECT c.relrowsecurity, c.relforcerowsecurity,
               (SELECT count(*) FROM pg_policies p WHERE p.schemaname='public' AND p.tablename='match_results')
        FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND c.relname='match_results'
        """
    ).fetchone()
    return {
        "database": str(connection.execute("SELECT current_database()").fetchone()[0]),
        "server_version": str(connection.execute("SELECT current_setting('server_version')").fetchone()[0]),
        "transaction_read_only": str(connection.execute("SHOW transaction_read_only").fetchone()[0]),
        "current_user": current_user,
        "match_results_rls": {
            "enabled": bool(rls[0]) if rls else None,
            "forced": bool(rls[1]) if rls else None,
            "policy_count": int(rls[2]) if rls else 0,
        },
        "alembic_revision": connection.execute(
            "SELECT version_num FROM public.alembic_version LIMIT 1"
        ).fetchone()[0],
        "table_counts": _table_counts(connection),
        "nan_columns": _nan_columns(connection),
    }


def _storage_state(production_env_path: Path, supplemental_env_path: Path | None) -> dict[str, Any]:
    values = load_env(production_env_path.resolve())
    if supplemental_env_path and supplemental_env_path.is_file():
        values = merge_missing_env_values(values, load_env(supplemental_env_path.resolve()))
    project_url = values.get("SUPABASE_URL", "").strip() or f"https://{PROJECT_REF}.supabase.co"
    if PROJECT_REF not in project_url:
        raise RuntimeError("supabase_project_reference_mismatch")
    base = project_url.rstrip("/") + "/storage/v1"
    key = required(values, "SUPABASE_STORAGE_SERVER_KEY")
    result: dict[str, Any] = {"production_mutations_performed": False, "buckets": {}}
    for bucket in ("reports", "resumes"):
        status, body = _request(base, key, "GET", f"/bucket/{bucket}")
        if status != 200:
            raise RuntimeError(f"storage_bucket_read_failed:{bucket}:http_{status}")
        details = json.loads(body.decode("utf-8"))
        names = _list_objects(base, key, bucket=bucket)
        result["buckets"][bucket] = {
            "private": details.get("public") is False,
            "object_count": len(names),
        }
    return result


def run(
    source_env_path: Path,
    production_env_path: Path,
    auth_env_path: Path,
    storage_supplemental_env_path: Path | None = None,
) -> dict[str, Any]:
    source_values, source_ca = source_database_config(source_env_path.resolve())
    production_values = load_env(production_env_path.resolve())
    target, production_ca = production_connection_config(
        production_values, expected_project_ref=PROJECT_REF
    )
    with connect_read_only(source_values, source_ca) as source, connect_read_only(target, production_ca) as production:
        source_state = _database_state(source)
        production_state = _database_state(production)
        match_results = {
            "source_rows": source_state["table_counts"].get("match_results", 0),
            "production_rows": production_state["table_counts"].get("match_results", 0),
            "source_nan_columns": source_state["nan_columns"].get("match_results", {}),
            "production_nan_columns": production_state["nan_columns"].get("match_results", {}),
            "production_catalog": _table_catalog(production, "match_results"),
        }
    auth_values = load_env(auth_env_path.resolve())
    supabase_url = auth_values.get("SUPABASE_URL") or f"https://{PROJECT_REF}.supabase.co"
    admin_key = auth_values.get("SUPABASE_AUTH_ADMIN_KEY") or auth_values.get("SUPABASE_SERVICE_ROLE_KEY", "")
    auth_users, auth_status = auth_admin_users(supabase_url, admin_key)
    storage = _storage_state(production_env_path, storage_supplemental_env_path)
    return {
        "status": "read_only_diagnostics_verified",
        "production_mutations_performed": False,
        "source": source_state,
        "production": production_state,
        "match_results": match_results,
        "auth": {
            "http_status": auth_status,
            "user_count": len(auth_users),
            "confirmed_count": sum(1 for user in auth_users if user.get("email_confirmed_at") or user.get("confirmed_at")),
        },
        "storage": storage,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-env", type=Path, default=Path(".env"))
    parser.add_argument("--production-env", type=Path, default=Path(".env.cloud.admin"))
    parser.add_argument("--auth-env", type=Path, default=Path(".env.cloud.admin"))
    parser.add_argument("--storage-supplemental-env", type=Path, default=Path(".env.cloud.runtime.admin.local"))
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.source_env, args.production_env, args.auth_env, args.storage_supplemental_env), sort_keys=True))
        return 0
    except Exception as exc:
        print(json.dumps({"status": "blocked", "production_mutations_performed": False, "error_type": type(exc).__name__, "safe_error": str(exc)[:240]}, sort_keys=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
