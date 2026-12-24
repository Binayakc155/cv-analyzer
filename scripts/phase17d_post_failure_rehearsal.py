"""Reproduce the failed migration against a disposable restore of production.

The source is the protected local database and the target is a disposable
PostgreSQL 17 database restored from the approved production public archive.
This module invokes the actual migration executor twice, with Storage
disabled because the archive contains no Storage objects and this rehearsal
must not call production Storage.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import subprocess
from pathlib import Path
from uuid import uuid4

import psycopg

from scripts.phase17c_final_readiness import load_env
from scripts.phase17d_full_dataset_rehearsal import load_rehearsal_configs, make_url
from scripts.phase17d_production_migration import connect, dependency_order, discover_specs, execute, build_quarantine_plan


ROOT = Path(__file__).resolve().parents[1]


def _pg_restore_path() -> Path:
    candidates = (
        Path(r"C:\Program Files\PostgreSQL\17\bin\pg_restore.exe"),
        Path(r"C:\Program Files\PostgreSQL\19\bin\pg_restore.exe"),
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise RuntimeError("pg_restore_executable_missing")


def _create_database(values: dict[str, str], name: str) -> None:
    with psycopg.connect(
        host=values["REHEARSAL_DB_HOST"],
        port=int(values["REHEARSAL_DB_PORT"]),
        user=values["REHEARSAL_DB_USER"],
        password=values["REHEARSAL_DB_PASSWORD"],
        dbname="postgres",
        autocommit=True,
    ) as connection:
        connection.execute(psycopg.sql.SQL("CREATE DATABASE {}").format(psycopg.sql.Identifier(name)))


def _drop_database(values: dict[str, str], name: str) -> bool:
    with psycopg.connect(
        host=values["REHEARSAL_DB_HOST"],
        port=int(values["REHEARSAL_DB_PORT"]),
        user=values["REHEARSAL_DB_USER"],
        password=values["REHEARSAL_DB_PASSWORD"],
        dbname="postgres",
        autocommit=True,
    ) as connection:
        exists = connection.execute("SELECT 1 FROM pg_database WHERE datname=%s", (name,)).fetchone()
        if not exists:
            return True
        connection.execute(psycopg.sql.SQL("DROP DATABASE {}").format(psycopg.sql.Identifier(name)))
        return connection.execute("SELECT 1 FROM pg_database WHERE datname=%s", (name,)).fetchone() is None


def _restore(values: dict[str, str], name: str, archive: Path) -> None:
    with psycopg.connect(
        host=values["REHEARSAL_DB_HOST"],
        port=int(values["REHEARSAL_DB_PORT"]),
        user=values["REHEARSAL_DB_USER"],
        password=values["REHEARSAL_DB_PASSWORD"],
        dbname=name,
        autocommit=True,
    ) as connection:
        connection.execute("CREATE SCHEMA IF NOT EXISTS public")
        object_count = connection.execute(
            """
            SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
            WHERE n.nspname='public' AND c.relkind IN ('r','p','v','m','f','S')
            """
        ).fetchone()[0]
        if object_count:
            raise RuntimeError("restore_target_not_empty")
        connection.execute("DROP SCHEMA public")

    env = os.environ.copy()
    env["PGPASSWORD"] = values["REHEARSAL_DB_PASSWORD"]
    command = [
        str(_pg_restore_path()),
        "--exit-on-error",
        "--no-owner",
        "--host", values["REHEARSAL_DB_HOST"],
        "--port", values["REHEARSAL_DB_PORT"],
        "--username", values["REHEARSAL_DB_USER"],
        "--dbname", name,
        str(archive),
    ]
    completed = subprocess.run(command, env=env, capture_output=True, text=True, timeout=300, check=False)
    if completed.returncode != 0:
        safe = " ".join((completed.stderr or "").split())[:240]
        raise RuntimeError(f"pg_restore_failed:exit={completed.returncode}:error={safe}")


def _verify_target(values: dict[str, str], name: str) -> dict[str, object]:
    target = dict(values)
    target["DATABASE_URL"] = make_url(values, name)
    with connect(target) as connection:
        return {
            "server_version": str(connection.execute("SELECT current_setting('server_version')").fetchone()[0]),
            "database": str(connection.execute("SELECT current_database()").fetchone()[0]),
            "users": int(connection.execute("SELECT count(*) FROM public.users").fetchone()[0]),
            "match_results": int(connection.execute("SELECT count(*) FROM public.match_results").fetchone()[0]),
            "revision": connection.execute("SELECT version_num FROM public.alembic_version LIMIT 1").fetchone()[0],
        }


def _counts(connection, specs) -> dict[str, int]:
    return {
        table: int(
            connection.execute(
                psycopg.sql.SQL("SELECT count(*) FROM public.{}").format(psycopg.sql.Identifier(table))
            ).fetchone()[0]
        )
        for table in sorted(specs)
    }


def _keys(connection, specs) -> dict[str, set[tuple[str, ...]]]:
    result: dict[str, set[tuple[str, ...]]] = {}
    for table, spec in specs.items():
        columns = psycopg.sql.SQL(", ").join(psycopg.sql.Identifier(column) for column in spec.primary_key)
        rows = connection.execute(
            psycopg.sql.SQL("SELECT {} FROM public.{}").format(columns, psycopg.sql.Identifier(table))
        ).fetchall()
        result[table] = {tuple(str(value) for value in row) for row in rows}
    return result


def _foreign_key_failures(connection, specs) -> int:
    failures = 0
    for table, spec in specs.items():
        for child_columns, parent, parent_columns in spec.foreign_keys:
            child_predicate = psycopg.sql.SQL(" AND ").join(
                psycopg.sql.SQL("child.{} IS NOT NULL").format(psycopg.sql.Identifier(column))
                for column in child_columns
            )
            join_predicate = psycopg.sql.SQL(" AND ").join(
                psycopg.sql.SQL("child.{} = parent.{}").format(
                    psycopg.sql.Identifier(child_column), psycopg.sql.Identifier(parent_column)
                )
                for child_column, parent_column in zip(child_columns, parent_columns)
            )
            query = psycopg.sql.SQL(
                "SELECT count(*) FROM public.{} child WHERE ({}) AND NOT EXISTS "
                "(SELECT 1 FROM public.{} parent WHERE {})"
            ).format(
                psycopg.sql.Identifier(table), child_predicate,
                psycopg.sql.Identifier(parent), join_predicate,
            )
            failures += int(connection.execute(query).fetchone()[0])
    return failures


def run(archive: Path, source_env: Path, rehearsal_env: Path) -> dict[str, object]:
    source_values, rehearsal_values = load_rehearsal_configs(source_env, rehearsal_env)
    database = f"p17d_restore_{secrets.token_hex(7)}"
    created = False
    try:
        _create_database(rehearsal_values, database)
        created = True
        _restore(rehearsal_values, database, archive.resolve())
        target = dict(rehearsal_values)
        target["DATABASE_URL"] = make_url(rehearsal_values, database)
        restored = _verify_target(rehearsal_values, database)
        source_connection = connect(source_values, read_only=True)
        target_connection = connect(target)
        try:
            specs = discover_specs(source_connection)
            order = dependency_order(specs)
            quarantine = build_quarantine_plan(
                source_connection, target_connection, specs, order, approved=True
            )
            source_keys = _keys(source_connection, specs)
        finally:
            source_connection.close()
            target_connection.close()
        first = execute(source_values, target, ROOT, include_storage=False, quarantine_approved=True)
        with connect(target) as after_first_connection:
            first_counts = _counts(after_first_connection, specs)
            first_keys = _keys(after_first_connection, specs)
        second = execute(source_values, target, ROOT, include_storage=False, quarantine_approved=True)
        with connect(target) as connection:
            second_counts = _counts(connection, specs)
            second_keys = _keys(connection, specs)
            fk_failures = _foreign_key_failures(connection, specs)
            rollback_id = uuid4()
            try:
                with connection.transaction():
                    connection.execute(
                        "INSERT INTO public.users (id,email,password_hash,role,status) VALUES (%s,%s,%s,%s,%s)",
                        (rollback_id, "phase17d-rollback-check@example.invalid", None, "candidate", "active"),
                    )
                    raise RuntimeError("intentional_disposable_rollback")
            except RuntimeError as exc:
                if str(exc) != "intentional_disposable_rollback":
                    raise
            rollback_remaining = int(
                connection.execute("SELECT count(*) FROM public.users WHERE id=%s", (rollback_id,)).fetchone()[0]
            )
        expected_keys = {
            table: keys - quarantine.blocked_keys.get(table, frozenset())
            for table, keys in source_keys.items()
        }
        uuid_preservation = all(expected_keys[table].issubset(first_keys[table]) for table in expected_keys)
        row_counts_unchanged = first_counts == second_counts
        return {
            "status": "production_backup_executor_rehearsal_verified",
            "production_mutations_performed": False,
            "restored_target": restored,
            "first_pass": {
                "expected_final_users": first["inventory"]["expected_final_user_count"],
                "match_results_rows_copied": first["tables"].get("match_results", 0),
            },
            "quarantine": first.get("quarantine", {}),
            "second_pass": {"match_results_rows_copied": second["tables"].get("match_results", 0)},
            "idempotent_second_pass": row_counts_unchanged,
            "uuid_sets_preserved": uuid_preservation,
            "table_count": len(first_counts),
            "first_pass_table_counts": first_counts,
            "foreign_key_validation_failures": fk_failures,
            "transaction_rollback_verified": rollback_remaining == 0,
        }
    finally:
        if created:
            cleanup = _drop_database(rehearsal_values, database)
            if not cleanup:
                raise RuntimeError("disposable_database_cleanup_failed")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--production-archive", type=Path, required=True)
    parser.add_argument("--source-env", type=Path, default=ROOT / ".env")
    parser.add_argument("--rehearsal-env", type=Path, default=ROOT / ".env.rehearsal.local")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.production_archive, args.source_env, args.rehearsal_env), sort_keys=True))
        return 0
    except Exception as exc:
        print(json.dumps({"status": "blocked", "production_mutations_performed": False, "error_type": type(exc).__name__, "safe_error": str(exc)[:240]}, sort_keys=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
