"""Host-side disposable replay for the Phase 17D production executor.

Reads only .env.rehearsal.local. It creates two generated PostgreSQL 17
databases, exercises the same discovery/order/copy functions as production,
and drops only databases created by this process.
"""

from __future__ import annotations

import secrets
from pathlib import Path

import psycopg

from scripts.phase17d_production_migration import (
    EXCLUDED_TABLES,
    connect,
    copy_table,
    dependency_order,
    discover_specs,
    load_env,
)
from scripts.phase17d_migration_adapters import adapt_jsonb


ROOT = Path(__file__).resolve().parents[1]
CURRENT_STAGE = "startup"


def set_stage(value: str) -> None:
    global CURRENT_STAGE
    CURRENT_STAGE = value


def initialize_synthetic_schema(connection: psycopg.Connection, expected_database: str) -> None:
    """Install the disposable replay schema before any fixture insertion."""
    actual = connection.execute("SELECT current_database()").fetchone()[0]
    if actual != expected_database:
        raise RuntimeError("rehearsal_database_target_mismatch")
    connection.execute("CREATE SCHEMA IF NOT EXISTS public")
    connection.execute(
        "CREATE TABLE public.users (id uuid PRIMARY KEY, email text NOT NULL, role text NOT NULL, status text NOT NULL, metadata jsonb NOT NULL)"
    )
    connection.execute(
        "CREATE TABLE public.child_rows (id uuid PRIMARY KEY, user_id uuid NOT NULL REFERENCES public.users(id), payload jsonb NOT NULL)"
    )
    connection.execute("CREATE TABLE public.refresh_sessions (id uuid PRIMARY KEY)")
    connection.execute("CREATE TABLE public.email_auth_tokens (id uuid PRIMARY KEY)")
    connection.commit()


def verify_synthetic_schema(connection: psycopg.Connection) -> None:
    tables = {
        row[0]
        for row in connection.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE'"
        ).fetchall()
    }
    required = {"users", "child_rows", "refresh_sessions", "email_auth_tokens"}
    if not required <= tables:
        raise RuntimeError("rehearsal_schema_initialization_incomplete")
    fk_count = connection.execute(
        "SELECT count(*) FROM pg_constraint WHERE connamespace='public'::regnamespace AND contype='f'"
    ).fetchone()[0]
    if int(fk_count) != 1:
        raise RuntimeError("rehearsal_schema_constraint_initialization_incomplete")


def main() -> int:
    set_stage("configuration")
    values = load_env(ROOT / ".env.rehearsal.local")
    host = values["REHEARSAL_DB_HOST"]
    port = int(values["REHEARSAL_DB_PORT"])
    user = values["REHEARSAL_DB_USER"]
    password = values["REHEARSAL_DB_PASSWORD"]
    token = secrets.token_hex(7)
    source_name = f"p17d_exec_src_{token}"
    target_name = f"p17d_exec_dst_{token}"
    set_stage("maintenance_connection")
    maintenance = psycopg.connect(host=host, port=port, user=user, password=password, dbname="postgres", autocommit=True)
    created: list[str] = []
    try:
        set_stage("disposable_database_creation")
        for name in (source_name, target_name):
            maintenance.execute(f'CREATE DATABASE "{name}"')
            created.append(name)
        conn_args = {"host": host, "port": port, "user": user, "password": password}
        set_stage("disposable_database_connections")
        source = psycopg.connect(dbname=source_name, **conn_args)
        target = psycopg.connect(dbname=target_name, **conn_args)
        try:
            set_stage("source_schema_initialization")
            initialize_synthetic_schema(source, source_name)
            set_stage("target_schema_initialization")
            initialize_synthetic_schema(target, target_name)
            set_stage("schema_verification")
            verify_synthetic_schema(source)
            verify_synthetic_schema(target)
            set_stage("source_fixture_insertion")
            source.execute(
                "INSERT INTO public.users (id,email,role,status,metadata) VALUES (%s,%s,%s,%s,%s)",
                (
                    "00000000-0000-0000-0000-000000000001",
                    "admin@example.invalid",
                    "administrator",
                    "active",
                    adapt_jsonb({"scope": ["synthetic"]}),
                ),
            )
            source.execute(
                "INSERT INTO public.child_rows (id,user_id,payload) VALUES (%s,%s,%s)",
                (
                    "00000000-0000-0000-0000-000000000002",
                    "00000000-0000-0000-0000-000000000001",
                    adapt_jsonb({"ok": True}),
                ),
            )
            source.commit()
            set_stage("source_catalog_discovery")
            specs = discover_specs(source)
            order = dependency_order(specs)
            if order != ["users", "child_rows"]:
                raise RuntimeError("rehearsal_dependency_order_unexpected")
            set_stage("executor_migration")
            with target.transaction():
                for table in order:
                    copy_table(source, target, specs[table])
            set_stage("executor_idempotency")
            with target.transaction():
                for table in order:
                    copy_table(source, target, specs[table])
            row = target.execute("SELECT role,status,metadata FROM public.users").fetchone()
            child = target.execute("SELECT count(*) FROM public.child_rows").fetchone()[0]
            if row[0] != "administrator" or row[1] != "disabled" or row[2]["scope"] != ["synthetic"] or child != 1:
                raise RuntimeError("executor_replay_verification_failed")
            set_stage("executor_rollback")
            before = target.execute("SELECT count(*) FROM public.users").fetchone()[0]
            try:
                with target.transaction():
                    target.execute(
                        "INSERT INTO public.child_rows (id,user_id,payload) VALUES (%s,%s,%s)",
                        ("00000000-0000-0000-0000-000000000003", "00000000-0000-0000-0000-000000000099", adapt_jsonb({"rollback": True})),
                    )
            except psycopg.Error:
                pass
            after = target.execute("SELECT count(*) FROM public.users").fetchone()[0]
            if before != after:
                raise RuntimeError("executor_transaction_rollback_failed")
            if EXCLUDED_TABLES & set(specs):
                raise RuntimeError("excluded_table_discovery_failed")
        finally:
            set_stage("disposable_connection_cleanup")
            source.close()
            target.close()
        set_stage("disposable_database_cleanup")
        for name in reversed(created):
            maintenance.execute(f'DROP DATABASE IF EXISTS "{name}"')
        remaining = maintenance.execute(
            "SELECT count(*) FROM pg_database WHERE datname = ANY(%s)",
            ([source_name, target_name],),
        ).fetchone()[0]
        if remaining:
            raise RuntimeError("disposable_database_cleanup_incomplete")
        print("phase17d_executor_rehearsal_status=passed")
        print("disposable_database_cleanup=passed")
        print("production_mutations_performed=false")
        print("synthetic_rows_and_credentials_printed=false")
        return 0
    finally:
        # Retry cleanup if an earlier stage failed. Only generated names are
        # ever considered, and the maintenance connection is autocommit.
        for name in reversed(created):
            maintenance.execute(f'DROP DATABASE IF EXISTS "{name}"')
        maintenance.close()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"phase17d_executor_rehearsal_status=blocked:{type(exc).__name__}:{exc};stage={CURRENT_STAGE}")
        raise SystemExit(2)
