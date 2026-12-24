"""Rehearse an extracted Supabase security catalog on disposable PostgreSQL 17.

This command never connects to Supabase.  It reads the exact, sanitized catalog
manifest produced by ``phase17d_security_manifest`` and applies only those RLS,
policy, role, grant, and default-privilege definitions to a disposable local
database.  Missing policy definitions, unknown roles, or unexpected object
names fail closed instead of causing the runner to invent access rules.
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import psycopg
from psycopg import sql

from scripts.phase17d_merge_rehearsal import (
    BASELINE_SQL,
    RECONCILIATION_SQL,
    connect,
    execute_script,
    load_env,
    required,
    scalar,
    set_revision,
    sql_file_hash,
    target_config,
    verify_fresh_destination,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = PROJECT_ROOT / "evaluation" / "cloud_migration" / "security_manifest_20261211_11.json"
DEFAULT_ENV = PROJECT_ROOT / ".env.rehearsal.local"
DEFAULT_REPORT = PROJECT_ROOT / "reports" / "phase17d_security_rehearsal_v1.json"
DISPOSABLE_NAME_RE = re.compile(r"^p17d_security_[0-9]{14}$")
EXPECTED_TABLES = 24
EXPECTED_RLS = 24
EXPECTED_POLICIES = 23
SAFE_MANAGED_ROLES = {
    "anon",
    "authenticated",
    "service_role",
    "cv_analyzer_app",
    "postgres",
    "pg_database_owner",
    "supabase_admin",
}
PRIVILEGES = {
    "SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE", "REFERENCES", "TRIGGER",
    "USAGE", "CREATE", "CONNECT", "EXECUTE", "MAINTAIN",
}
COMMANDS = {"ALL", "SELECT", "INSERT", "UPDATE", "DELETE"}
OBJECT_TYPES = {"r": "TABLES", "S": "SEQUENCES", "f": "FUNCTIONS", "T": "TYPES", "n": "SCHEMAS"}


class ReplayOperationError(RuntimeError):
    def __init__(self, stage: str, statement_type: str, cause: BaseException) -> None:
        self.stage = stage
        self.statement_type = statement_type
        self.cause = cause
        super().__init__(str(cause))


def replay_operation(stage: str, statement_type: str, operation: Any) -> Any:
    try:
        return operation()
    except ReplayOperationError:
        raise
    except Exception as exc:  # noqa: BLE001 - converted at the sanitized report boundary
        raise ReplayOperationError(stage, statement_type, exc) from exc


def safe_error(
    exc: BaseException,
    stage: str | None = None,
    statement_type: str | None = None,
) -> dict[str, Any]:
    cause = exc.cause if isinstance(exc, ReplayOperationError) else exc
    diagnostic = getattr(cause, "diag", None)
    message = getattr(diagnostic, "message_primary", None) or str(cause)
    message = re.sub(r"(?i)postgres(?:ql)?://\S+", "[redacted-database-uri]", message)
    message = re.sub(r"(?i)(password\s*[=:]\s*)\S+", r"\1[redacted]", message)
    return {
        "exception_type": type(cause).__name__,
        "sqlstate": getattr(cause, "sqlstate", None),
        "message": message[:500],
        "stage": exc.stage if isinstance(exc, ReplayOperationError) else (stage or "unknown"),
        "statement_type": statement_type or (exc.statement_type if isinstance(exc, ReplayOperationError) else "unknown"),
        "phase": stage if isinstance(exc, ReplayOperationError) and stage else None,
    }


def manifest_catalog(manifest: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if manifest.get("status") != "catalog_verified":
        raise RuntimeError("security_manifest_not_catalog_verified")
    projects = manifest.get("projects", {})
    for source in ("rehearsal", "production"):
        catalog = projects.get(source)
        if isinstance(catalog, dict) and "policies" in catalog and "table_rls" in catalog:
            return source, catalog
    raise RuntimeError("security_manifest_missing_exact_catalog")


def identifiers(value: list[str], *, allow_public: bool = True) -> sql.Composed:
    parts: list[sql.Composable] = []
    for role in value:
        if role.upper() == "PUBLIC" and allow_public:
            parts.append(sql.SQL("PUBLIC"))
        elif role in SAFE_MANAGED_ROLES:
            parts.append(sql.Identifier(role))
        else:
            raise RuntimeError(f"unknown_security_role:{role}")
    if not parts:
        raise RuntimeError("policy_roles_empty")
    return sql.SQL(", ").join(parts)


def role_or_public(value: str) -> sql.Composable:
    if value.upper() == "PUBLIC":
        return sql.SQL("PUBLIC")
    if value in SAFE_MANAGED_ROLES:
        return sql.Identifier(value)
    raise RuntimeError(f"unknown_security_role:{value}")


def maintenance_database(values: dict[str, str]) -> str:
    source_db = required(values, "REHEARSAL_DB_NAME")
    maintenance_db = values.get("REHEARSAL_MAINTENANCE_DB", source_db).strip()
    if not maintenance_db:
        raise RuntimeError("rehearsal_maintenance_database_missing")
    if DISPOSABLE_NAME_RE.fullmatch(maintenance_db):
        raise RuntimeError("rehearsal_maintenance_database_must_not_be_disposable")
    return maintenance_db


def connect_maintenance(config: dict[str, Any]) -> psycopg.Connection:
    """Open the maintenance connection in autocommit mode from the start.

    PostgreSQL database creation and removal cannot run inside a transaction.
    Initializing autocommit in ``psycopg.connect`` avoids changing it after a
    diagnostic query has already put the connection in INTRANS state.
    """
    return psycopg.connect(
        host=config["host"],
        port=config["port"],
        user=config["user"],
        password=config["password"],
        dbname=config["maintenance_db"],
        connect_timeout=15,
        autocommit=True,
    )


def ensure_roles(connection: psycopg.Connection, catalog: dict[str, Any]) -> None:
    role_items = {str(item["name"]): item for item in catalog.get("roles", [])}
    required_names = set(role_items)
    required_names.update(
        str(item["owner"])
        for item in catalog.get("default_privileges", [])
        if item.get("owner")
    )
    required_names.update(
        str(item["grantee"])
        for item in catalog.get("table_privileges", [])
        if item.get("grantee") and str(item["grantee"]).upper() != "PUBLIC"
    )
    required_names.update(
        str(item["grantee"])
        for item in catalog.get("schema_privileges", [])
        if item.get("grantee") and str(item["grantee"]).upper() != "PUBLIC"
    )
    required_names.update(
        str(role)
        for item in catalog.get("policies", [])
        for role in item.get("roles", [])
        if str(role).upper() != "PUBLIC"
    )
    for name in sorted(required_names):
        if name not in SAFE_MANAGED_ROLES:
            raise RuntimeError(f"unknown_security_role:{name}")
        if not scalar(connection, "SELECT 1 FROM pg_roles WHERE rolname=%s", name):
            connection.execute(
                sql.SQL("CREATE ROLE {} NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS").format(
                    sql.Identifier(name)
                )
            )
        if name not in {"postgres", "pg_database_owner"}:
            connection.execute(
                sql.SQL("ALTER ROLE {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS").format(
                    sql.Identifier(name)
                )
            )
            item = role_items.get(name, {})
            if bool(item.get("login")):
                connection.execute(sql.SQL("ALTER ROLE {} LOGIN").format(sql.Identifier(name)))
            else:
                connection.execute(sql.SQL("ALTER ROLE {} NOLOGIN").format(sql.Identifier(name)))


def apply_rls_and_policies(connection: psycopg.Connection, catalog: dict[str, Any]) -> None:
    tables = catalog.get("table_rls", [])
    if len(tables) != EXPECTED_TABLES:
        raise RuntimeError("security_manifest_table_count_mismatch")
    for item in tables:
        table = str(item["table"])
        connection.execute(
            sql.SQL("ALTER TABLE public.{} {}").format(
                sql.Identifier(table),
                sql.SQL("ENABLE ROW LEVEL SECURITY") if item["enabled"] else sql.SQL("DISABLE ROW LEVEL SECURITY"),
            )
        )
        connection.execute(
            sql.SQL("ALTER TABLE public.{} {}").format(
                sql.Identifier(table),
                sql.SQL("FORCE ROW LEVEL SECURITY") if item["forced"] else sql.SQL("NO FORCE ROW LEVEL SECURITY"),
            )
        )

    policies = catalog.get("policies", [])
    if len(policies) != EXPECTED_POLICIES:
        raise RuntimeError("security_manifest_policy_count_mismatch")
    for item in policies:
        table = str(item["table"])
        name = str(item["name"])
        command = str(item["command"]).upper()
        if command not in COMMANDS:
            raise RuntimeError(f"unsupported_policy_command:{command}")
        mode = "PERMISSIVE" if bool(item["permissive"]) else "RESTRICTIVE"
        statement = sql.SQL("CREATE POLICY {} ON public.{} AS {} FOR {} TO {}").format(
            sql.Identifier(name),
            sql.Identifier(table),
            sql.SQL(mode),
            sql.SQL(command),
            identifiers([str(role) for role in item.get("roles", [])]),
        )
        if item.get("using") is not None:
            statement += sql.SQL(" USING ({})").format(sql.SQL(str(item["using"])))
        if item.get("with_check") is not None:
            statement += sql.SQL(" WITH CHECK ({})").format(sql.SQL(str(item["with_check"])))
        connection.execute(
            sql.SQL("DROP POLICY IF EXISTS {} ON public.{}").format(sql.Identifier(name), sql.Identifier(table))
        )
        connection.execute(statement)


def apply_table_privileges(connection: psycopg.Connection, catalog: dict[str, Any]) -> None:
    # Remove only Data API access before replaying the exact catalog grants.
    for role in ("PUBLIC", "anon", "authenticated", "service_role"):
        connection.execute(
            sql.SQL("REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA public FROM {}").format(role_or_public(role))
        )
    for item in catalog.get("table_privileges", []):
        privilege = str(item["privilege"]).upper()
        grantee = str(item["grantee"])
        table = str(item["table"])
        if privilege not in PRIVILEGES:
            raise RuntimeError(f"unsupported_table_privilege:{privilege}")
        if grantee == "postgres":
            continue  # owner privileges are implicit in this disposable database.
        connection.execute(
            sql.SQL("GRANT {} ON TABLE public.{} TO {}{}").format(
                sql.SQL(privilege),
                sql.Identifier(table),
                role_or_public(grantee),
                sql.SQL(" WITH GRANT OPTION") if item.get("grantable") else sql.SQL(""),
            )
        )


def apply_schema_privileges(connection: psycopg.Connection, catalog: dict[str, Any]) -> None:
    for role in ("PUBLIC", "anon", "authenticated", "service_role"):
        connection.execute(
            sql.SQL("REVOKE ALL PRIVILEGES ON SCHEMA public FROM {}").format(role_or_public(role))
        )
    for item in catalog.get("schema_privileges", []):
        privilege = str(item["privilege"]).upper()
        grantee = str(item["grantee"])
        if privilege not in {"USAGE", "CREATE"}:
            raise RuntimeError(f"unsupported_schema_privilege:{privilege}")
        if grantee == "postgres":
            continue
        if grantee == "cv_analyzer_app" and privilege == "CREATE":
            raise RuntimeError("runtime_schema_create_grant_in_manifest")
        connection.execute(
            sql.SQL("GRANT {} ON SCHEMA public TO {}{}").format(
                sql.SQL(privilege),
                role_or_public(grantee),
                sql.SQL(" WITH GRANT OPTION") if item.get("grantable") else sql.SQL(""),
            )
        )


def apply_default_privileges(connection: psycopg.Connection, catalog: dict[str, Any]) -> None:
    seen: set[tuple[str, str, str]] = set()
    for item in catalog.get("default_privileges", []):
        owner = str(item["owner"])
        schema = str(item.get("schema") or "")
        object_type = str(item["object_type"])
        privilege = str(item["privilege"]).upper()
        grantee = str(item["grantee"])
        if owner not in SAFE_MANAGED_ROLES or schema not in {"", "public"}:
            raise RuntimeError("default_privilege_owner_or_schema_not_reproducible")
        if object_type not in OBJECT_TYPES or privilege not in PRIVILEGES:
            raise RuntimeError("unsupported_default_privilege")
        if schema != "public":
            continue
        key = (owner, schema, object_type)
        if key not in seen:
            connection.execute(
                sql.SQL("ALTER DEFAULT PRIVILEGES FOR ROLE {} IN SCHEMA public REVOKE ALL PRIVILEGES ON {} FROM PUBLIC").format(
                    sql.Identifier(owner), sql.SQL(OBJECT_TYPES[object_type])
                )
            )
            seen.add(key)
        if grantee == "postgres":
            continue
        connection.execute(
            sql.SQL("ALTER DEFAULT PRIVILEGES FOR ROLE {} IN SCHEMA public GRANT {} ON {} TO {}{}").format(
                sql.Identifier(owner), sql.SQL(privilege), sql.SQL(OBJECT_TYPES[object_type]), role_or_public(grantee),
                sql.SQL(" WITH GRANT OPTION") if item.get("grantable") else sql.SQL(""),
            )
        )


def actual_security(connection: psycopg.Connection) -> dict[str, Any]:
    tables = int(scalar(connection, "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind IN ('r','p')"))
    rls = int(scalar(connection, "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind IN ('r','p') AND c.relrowsecurity"))
    policies = int(scalar(connection, "SELECT count(*) FROM pg_policies WHERE schemaname='public'"))
    api_grants = int(scalar(connection, "SELECT count(*) FROM information_schema.table_privileges WHERE table_schema='public' AND grantee IN ('anon','authenticated') AND privilege_type IN ('SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER')"))
    service_role_grants = int(scalar(connection, "SELECT count(*) FROM information_schema.table_privileges WHERE table_schema='public' AND grantee='service_role' AND privilege_type IN ('SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER')"))
    runtime = connection.execute("SELECT rolcanlogin, rolsuper, rolbypassrls, rolcreaterole, rolcreatedb FROM pg_roles WHERE rolname='cv_analyzer_app'").fetchone()
    if runtime is None:
        raise RuntimeError("runtime_role_missing_after_security_rehearsal")
    schema_create = bool(scalar(connection, "SELECT has_schema_privilege('cv_analyzer_app','public','CREATE')"))
    alembic_dml = bool(scalar(connection, "SELECT has_table_privilege('cv_analyzer_app','public.alembic_version','INSERT,UPDATE,DELETE,TRUNCATE')"))
    runtime_select = bool(scalar(connection, "SELECT has_table_privilege('cv_analyzer_app','public.users','SELECT')"))
    return {
        "public_table_count": tables,
        "rls_enabled_table_count": rls,
        "policy_count": policies,
        "unauthorized_anon_authenticated_table_grants": api_grants,
        "unauthorized_service_role_table_grants": service_role_grants,
        "runtime_role": {
            "login": bool(runtime[0]), "superuser": bool(runtime[1]), "bypass_rls": bool(runtime[2]),
            "create_role": bool(runtime[3]), "create_database": bool(runtime[4]),
        },
        "runtime_schema_create": schema_create,
        "runtime_alembic_dml": alembic_dml,
        "runtime_users_select": runtime_select,
    }


def run(manifest_path: Path, env_path: Path, report_path: Path) -> int:
    report: dict[str, Any] = {
        "phase": "17D-security-rehearsal",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "blocked",
        "decision": "NO-GO",
        "production_mutations_performed": False,
        "cloud_database_writes": False,
        "credentials_or_application_rows_recorded": False,
        "target": {"host": "127.0.0.1", "port": 5433, "database_name_recorded": False},
        "cleanup": {
            "runner_created_disposable_database": False,
            "disposable_database_removed": False,
        },
    }
    config: dict[str, Any] | None = None
    dbname = ""
    created_disposable = False
    committed = False
    admin: psycopg.Connection | None = None
    connection: psycopg.Connection | None = None
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        source, catalog = manifest_catalog(manifest)
        report["manifest_source"] = {"project": source, "project_ref": catalog.get("project_ref")}
        values = load_env(env_path)
        config = target_config(values)
        config["maintenance_db"] = maintenance_database(values)
        admin = replay_operation(
            "connect_maintenance_database",
            "CONNECT",
            lambda: connect_maintenance(config),
        )
        server_version = str(scalar(admin, "SELECT current_setting('server_version')"))
        if not server_version.startswith("17."):
            raise RuntimeError("rehearsal_server_must_be_postgresql_17")
        report["target"]["server_version"] = server_version
        dbname = "p17d_security_" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        if not DISPOSABLE_NAME_RE.fullmatch(dbname):
            raise RuntimeError("invalid_disposable_database_name")
        if scalar(admin, "SELECT 1 FROM pg_database WHERE datname=%s", dbname):
            raise RuntimeError("disposable_database_name_already_exists")
        replay_operation(
            "create_disposable_database",
            "CREATE DATABASE",
            lambda: admin.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(dbname))),
        )
        created_disposable = True
        report["cleanup"]["runner_created_disposable_database"] = True
        admin.close()
        admin = None
        connection = replay_operation(
            "connect_disposable_database",
            "CONNECT",
            lambda: connect(config, dbname),
        )
        replay_operation("verify_fresh_destination", "SELECT", lambda: verify_fresh_destination(connection))
        replay_operation("drop_empty_public_schema", "DROP SCHEMA", lambda: connection.execute("DROP SCHEMA public"))
        replay_operation("recreate_public_schema", "CREATE SCHEMA", lambda: connection.execute("CREATE SCHEMA public"))
        # The reviewed baseline contains policy definitions referencing the
        # runtime role, so create only the catalog-listed disposable roles
        # before replaying that SQL. No production role is touched.
        replay_operation("replay_catalog_roles", "CREATE/ALTER ROLE", lambda: ensure_roles(connection, catalog))
        replay_operation("replay_schema_baseline", "SQL SCRIPT", lambda: execute_script(connection, BASELINE_SQL))
        replay_operation("record_baseline_revision", "UPDATE", lambda: set_revision(connection, "20261211_10"))
        replay_operation("replay_schema_reconciliation", "SQL SCRIPT", lambda: execute_script(connection, RECONCILIATION_SQL))
        replay_operation("record_final_revision", "UPDATE", lambda: set_revision(connection, "20261211_11"))
        replay_operation("replay_rls_and_policies", "ALTER TABLE/CREATE POLICY", lambda: apply_rls_and_policies(connection, catalog))
        replay_operation("replay_table_privileges", "GRANT/REVOKE TABLE", lambda: apply_table_privileges(connection, catalog))
        replay_operation("replay_schema_privileges", "GRANT/REVOKE SCHEMA", lambda: apply_schema_privileges(connection, catalog))
        replay_operation("replay_default_privileges", "ALTER DEFAULT PRIVILEGES", lambda: apply_default_privileges(connection, catalog))
        actual = replay_operation("verify_security_invariants", "SELECT", lambda: actual_security(connection))
        report["security"] = actual
        report["source_sql_hashes"] = {
            "baseline_20261211_10_sha256": sql_file_hash(BASELINE_SQL),
            "reconciliation_sql_sha256": sql_file_hash(RECONCILIATION_SQL),
            "manifest_sha256": __import__("hashlib").sha256(manifest_path.read_bytes()).hexdigest(),
        }
        passed = (
            actual["public_table_count"] == EXPECTED_TABLES
            and actual["rls_enabled_table_count"] == EXPECTED_RLS
            and actual["policy_count"] == EXPECTED_POLICIES
            and actual["unauthorized_anon_authenticated_table_grants"] == 0
            and actual["unauthorized_service_role_table_grants"] == 0
            and actual["runtime_role"]["login"]
            and not actual["runtime_role"]["superuser"]
            and not actual["runtime_role"]["bypass_rls"]
            and not actual["runtime_role"]["create_role"]
            and not actual["runtime_role"]["create_database"]
            and not actual["runtime_schema_create"]
            and not actual["runtime_alembic_dml"]
            and actual["runtime_users_select"]
        )
        if not passed:
            raise RuntimeError("security_invariant_verification_failed")
        replay_operation("commit_security_replay", "COMMIT", lambda: connection.commit())
        committed = True
        report["status"] = "security_rehearsal_verified"
        report["decision"] = "GO_FOR_SECURITY_PACKAGE_ONLY"
        code = 0
    except Exception as exc:  # noqa: BLE001 - sanitized report boundary
        report["error"] = safe_error(exc)
        code = 2
    finally:
        if connection is not None:
            if not committed:
                try:
                    connection.rollback()
                except Exception:
                    pass
            connection.close()
        if admin is not None:
            admin.close()
        if config is not None and created_disposable and dbname and DISPOSABLE_NAME_RE.fullmatch(dbname):
            try:
                admin = replay_operation(
                    "connect_cleanup_maintenance_database",
                    "CONNECT",
                    lambda: connect_maintenance(config),
                )
                exists = scalar(admin, "SELECT 1 FROM pg_database WHERE datname=%s", dbname)
                report["cleanup"]["disposable_database_existed"] = bool(exists)
                if exists:
                    replay_operation(
                        "drop_disposable_database",
                        "DROP DATABASE",
                        lambda: admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(dbname))),
                    )
                    report["cleanup"]["disposable_database_removed"] = True
                else:
                    report["cleanup"]["disposable_database_not_found"] = True
            except Exception as exc:  # noqa: BLE001 - sanitized report boundary
                report["cleanup"]["error"] = safe_error(exc, "cleanup")
                code = 2
            finally:
                if admin is not None:
                    admin.close()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"phase17d_security_rehearsal_status={report['status']}")
    print(f"report={report_path}")
    print("production_mutations_performed=false")
    print("credentials_and_application_rows_printed=false")
    return code


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--env", type=Path, default=DEFAULT_ENV)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    return run(args.manifest, args.env, args.report)


if __name__ == "__main__":
    raise SystemExit(main())
