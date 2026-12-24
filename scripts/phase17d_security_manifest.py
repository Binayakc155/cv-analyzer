"""Extract a sanitized, read-only Supabase security catalog.

The command distinguishes the original production project from the temporary
rehearsal project and records only catalog metadata: RLS flags, policy text,
role attributes, grants, and default privileges. It never selects application
rows, credentials, Auth identities, or storage objects.

Run with module invocation from the authorized host account because the source
environment files are ACL-protected.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import psycopg

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = PROJECT_ROOT / "evaluation" / "cloud_migration" / "security_manifest_20261211_11.json"
EXPECTED_REFS = {
    "production": "webmgxidfqqiviconzhg",
    "rehearsal": "klwxduuedqjeuiilorgm",
}
KNOWN_ROLES = [
    "anon",
    "authenticated",
    "service_role",
    "cv_analyzer_app",
    "postgres",
    "pg_database_owner",
    "supabase_admin",
]

sys.path.insert(0, str(PROJECT_ROOT))

from scripts.phase17c_final_readiness import (  # noqa: E402
    connect_read_only,
    load_env,
    parse_pg_uri,
    production_connection_config,
    required,
)


def safe_error(exc: BaseException) -> dict[str, str]:
    return {"exception_type": type(exc).__name__, "category": type(exc).__name__}


def json_value(value: Any) -> Any:
    if isinstance(value, (list, tuple)):
        return [json_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): json_value(item) for key, item in value.items()}
    return value


def source_target(source: str) -> tuple[dict[str, Any], str]:
    if source == "production":
        env = load_env(PROJECT_ROOT / ".env.cloud.admin")
        target, ca_path = production_connection_config(
            env, expected_project_ref=EXPECTED_REFS[source]
        )
        return target, ca_path

    env = load_env(PROJECT_ROOT / ".env.cloud.rehearsal.admin.local")
    uri = required(env, "REHEARSAL_ADMIN_DATABASE_URL")
    target = parse_pg_uri(uri)
    if target["host"].lower() in {"localhost", "127.0.0.1", "::1"}:
        raise RuntimeError("rehearsal_target_must_not_be_loopback")
    if EXPECTED_REFS[source] not in target["user"] and EXPECTED_REFS[source] not in uri:
        raise RuntimeError("rehearsal_project_mismatch")
    if target.get("sslmode", "").lower() != "verify-full":
        raise RuntimeError("rehearsal_tls_verify_full_required")
    env_ca = env.get("CLOUD_DATABASE_CA_PATH") or env.get("SUPABASE_DATABASE_CA_PATH", "")
    ca_path = env_ca or target.get("sslrootcert", "")
    if not ca_path or not Path(ca_path).expanduser().is_file():
        raise RuntimeError("rehearsal_ca_certificate_missing")
    target["sslmode"] = "verify-full"
    return target, str(Path(ca_path).expanduser())


def catalog(connection: psycopg.Connection, source: str) -> dict[str, Any]:
    table_rows = connection.execute(
        """
        SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p')
        ORDER BY c.relname
        """
    ).fetchall()
    policy_rows = connection.execute(
        """
        SELECT schemaname, tablename, policyname, permissive, roles, cmd, qual, with_check
        FROM pg_policies
        WHERE schemaname = 'public'
        ORDER BY tablename, policyname
        """
    ).fetchall()
    role_rows = connection.execute(
        """
        SELECT rolname, rolsuper, rolcreaterole, rolcreatedb, rolcanlogin,
               rolreplication, rolbypassrls, rolconnlimit
        FROM pg_roles
        WHERE rolname = ANY(%s)
        ORDER BY rolname
        """,
        (KNOWN_ROLES,),
    ).fetchall()
    table_privilege_rows = connection.execute(
        """
        SELECT table_name, grantee, privilege_type, is_grantable
        FROM information_schema.table_privileges
        WHERE table_schema = 'public'
        ORDER BY table_name, grantee, privilege_type
        """
    ).fetchall()
    schema_privilege_rows = connection.execute(
        """
        SELECT n.nspname,
               CASE WHEN acl.grantee = 0 THEN 'PUBLIC' ELSE pg_get_userbyid(acl.grantee) END,
               acl.privilege_type,
               acl.is_grantable
        FROM pg_namespace n
        CROSS JOIN LATERAL aclexplode(COALESCE(n.nspacl, acldefault('n', n.nspowner))) acl
        WHERE n.nspname = 'public'
        ORDER BY 2, 3
        """
    ).fetchall()
    default_privilege_rows = connection.execute(
        """
        SELECT owner.rolname,
               COALESCE(ns.nspname, ''),
               d.defaclobjtype,
               CASE WHEN acl.grantee = 0 THEN 'PUBLIC' ELSE pg_get_userbyid(acl.grantee) END,
               acl.privilege_type,
               acl.is_grantable
        FROM pg_default_acl d
        JOIN pg_roles owner ON owner.oid = d.defaclrole
        LEFT JOIN pg_namespace ns ON ns.oid = d.defaclnamespace
        CROSS JOIN LATERAL aclexplode(d.defaclacl) acl
        WHERE ns.nspname = 'public' OR d.defaclnamespace IS NULL
        ORDER BY owner.rolname, d.defaclobjtype, 4, 5
        """
    ).fetchall()

    table_rls = [
        {"table": str(row[0]), "enabled": bool(row[1]), "forced": bool(row[2])}
        for row in table_rows
    ]
    policies = [
        {
            "schema": str(row[0]),
            "table": str(row[1]),
            "name": str(row[2]),
            "permissive": str(row[3]).upper() == "PERMISSIVE" or row[3] is True,
            "roles": [str(role) for role in (row[4] or [])],
            "command": str(row[5]),
            "using": None if row[6] is None else str(row[6]),
            "with_check": None if row[7] is None else str(row[7]),
        }
        for row in policy_rows
    ]
    roles = [
        {
            "name": str(row[0]),
            "superuser": bool(row[1]),
            "create_role": bool(row[2]),
            "create_database": bool(row[3]),
            "login": bool(row[4]),
            "replication": bool(row[5]),
            "bypass_rls": bool(row[6]),
            "connection_limit": int(row[7]),
        }
        for row in role_rows
    ]
    table_privileges = [
        {
            "table": str(row[0]),
            "grantee": str(row[1]),
            "privilege": str(row[2]),
            "grantable": str(row[3]).upper() == "YES" or row[3] is True,
        }
        for row in table_privilege_rows
    ]
    schema_privileges = [
        {
            "schema": str(row[0]),
            "grantee": str(row[1]),
            "privilege": str(row[2]),
            "grantable": bool(row[3]),
        }
        for row in schema_privilege_rows
    ]
    default_privileges = [
        {
            "owner": str(row[0]),
            "schema": str(row[1]),
            "object_type": str(row[2]),
            "grantee": str(row[3]),
            "privilege": str(row[4]),
            "grantable": bool(row[5]),
        }
        for row in default_privilege_rows
    ]
    unauthorized_api_grants = [
        item
        for item in table_privileges
        if item["grantee"] in {"anon", "authenticated"}
        and item["privilege"] in {"SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE", "REFERENCES", "TRIGGER"}
    ]
    unauthorized_service_role_grants = [
        item
        for item in table_privileges
        if item["grantee"] == "service_role"
        and item["privilege"] in {"SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE", "REFERENCES", "TRIGGER"}
    ]
    rls_count = sum(1 for item in table_rls if item["enabled"])
    expected = source == "rehearsal"
    counts_match = (
        not expected
        or (len(table_rls) == 24 and rls_count == 24 and len(policies) == 23)
    )
    runtime = next((item for item in roles if item["name"] == "cv_analyzer_app"), None)
    runtime_safe = bool(
        runtime
        and runtime["login"]
        and not runtime["superuser"]
        and not runtime["bypass_rls"]
        and not runtime["create_role"]
        and not runtime["create_database"]
        and not any(
            item["grantee"] == "cv_analyzer_app"
            and item["table"] == "alembic_version"
            and item["privilege"] != "SELECT"
            for item in table_privileges
        )
        and not any(
            item["grantee"] == "cv_analyzer_app"
            and item["privilege"] == "CREATE"
            for item in schema_privileges
        )
    )
    return {
        "source": source,
        "project_ref": EXPECTED_REFS[source],
        "database": str(connection.info.dbname),
        "server_version": str(connection.execute("SELECT current_setting('server_version')").fetchone()[0]),
        "table_rls": table_rls,
        "policies": policies,
        "roles": roles,
        "schema_privileges": schema_privileges,
        "table_privileges": table_privileges,
        "default_privileges": default_privileges,
        "summary": {
            "public_table_count": len(table_rls),
            "rls_enabled_table_count": rls_count,
            "policy_count": len(policies),
            "unauthorized_anon_authenticated_table_grants": len(unauthorized_api_grants),
            "unauthorized_service_role_table_grants": len(unauthorized_service_role_grants),
            "runtime_table_grant_count": sum(1 for item in table_privileges if item["grantee"] == "cv_analyzer_app"),
            "runtime_accessible_table_count": len({item["table"] for item in table_privileges if item["grantee"] == "cv_analyzer_app"}),
            "runtime_role_safe": runtime_safe,
            "expected_rehearsal_counts_match": counts_match,
        },
        "private_values_recorded": False,
        "application_rows_selected": False,
    }


def extract(source: str) -> dict[str, Any]:
    target, ca_path = source_target(source)
    with connect_read_only(target, ca_path) as connection:
        return catalog(connection, source)


def run(sources: list[str], output: Path) -> int:
    result: dict[str, Any] = {
        "manifest_version": "phase17d-security-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "blocked",
        "production_mutations_performed": False,
        "projects": {},
        "credentials_or_rows_recorded": False,
    }
    for source in sources:
        try:
            result["projects"][source] = extract(source)
        except Exception as exc:  # noqa: BLE001 - sanitized report boundary
            result["projects"][source] = {
                "source": source,
                "project_ref": EXPECTED_REFS[source],
                "status": "blocked",
                "error": safe_error(exc),
                "private_values_recorded": False,
                "application_rows_selected": False,
            }
    successful = [item for item in result["projects"].values() if "summary" in item]
    result["status"] = (
        "catalog_verified"
        if successful
        and all(
            item["summary"]["unauthorized_anon_authenticated_table_grants"] == 0
            and item["summary"].get("unauthorized_service_role_table_grants", 0) == 0
            and item["summary"]["runtime_role_safe"]
            and (not item["source"] == "rehearsal" or item["summary"]["expected_rehearsal_counts_match"])
            for item in successful
        )
        and len(successful) == len(sources)
        else "blocked"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"phase17d_security_manifest_status={result['status']}")
    print(f"sources={','.join(sources)}")
    print(f"manifest={output}")
    print("credentials_and_application_rows_printed=false")
    return 0 if result["status"] == "catalog_verified" else 2


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", choices=("production", "rehearsal", "both"), default="both")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    sources = ["production", "rehearsal"] if args.source == "both" else [args.source]
    return run(sources, args.output)


if __name__ == "__main__":
    raise SystemExit(main())
