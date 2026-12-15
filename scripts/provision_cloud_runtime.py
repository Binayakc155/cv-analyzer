"""Approval-gated provisioning for the existing cloud runtime role.

The script never prints the generated password. It performs no mutation unless
``--execute`` is supplied and an administrator connection is explicitly
provided through an ignored environment file.
"""

from __future__ import annotations

import argparse
import os
import re
import secrets
from pathlib import Path

import psycopg
from psycopg import sql

from scripts.cloud_database_common import base_report, cloud_settings, load_requested_env, safe_error, write_report


def provision_runtime_role(connection: psycopg.Connection, role: str, generated_password: str) -> None:
    """Apply approved least-privilege attributes and verify the role invariant."""
    with connection.cursor() as cursor:
        cursor.execute(
            "select rolsuper from pg_roles where rolname = %s",
            (role,),
        )
        existing = cursor.fetchone()
        if existing is None:
            raise RuntimeError("The approved runtime role does not exist")
        if existing[0]:
            raise RuntimeError("The approved runtime role is unexpectedly a superuser")
        cursor.execute(
            sql.SQL(
                "alter role {} login nobypassrls "
                "nocreatedb nocreaterole noinherit password {}"
            ).format(sql.Identifier(role), sql.Literal(generated_password))
        )
        cursor.execute(
            "select rolcanlogin, rolsuper, rolbypassrls, rolcreatedb, rolcreaterole, rolinherit "
            "from pg_roles where rolname = %s",
            (role,),
        )
        verified = cursor.fetchone()
        if verified != (True, False, False, False, False, False):
            raise RuntimeError("The runtime role did not satisfy the approved least-privilege invariant")
    connection.commit()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--env-file", help="Ignored local cloud environment file")
    parser.add_argument("--execute", action="store_true", help="Perform the explicitly approved role mutation")
    parser.add_argument("--runtime-password-file", default=".env.cloud.runtime", help="Ignored local file for the generated password")
    parser.add_argument("--output", default="reports/cloud_database_integration_v1.json")
    args = parser.parse_args()
    report = base_report("16A-3")
    report["operation"] = "runtime_role_provisioning"
    try:
        load_requested_env(args.env_file)
        settings = cloud_settings(require_runtime_password=False)
        role = settings.cloud_database_user
        admin_url = os.environ.get("CLOUD_ADMIN_DATABASE_URL", "").strip()
        admin_password = os.environ.get("CLOUD_ADMIN_DATABASE_PASSWORD", "")
        report["runtime_role"] = role or "configured_runtime_role_required"
        if not admin_url or not admin_password:
            report["blocker"] = "CLOUD_ADMIN_DATABASE_URL and CLOUD_ADMIN_DATABASE_PASSWORD are required; no administrative connection was attempted"
            report["checks"] = {"cloud_settings": "passed", "admin_access": "blocked_missing"}
            write_report(args.output, report)
            return 2
        if not role or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", role) or role.lower() in {"postgres", "admin", "administrator"}:
            raise RuntimeError("CLOUD_DATABASE_USER must be a non-administrator SQL identifier")
        if not args.execute:
            report["blocker"] = "Role mutation is approval-gated; rerun with --execute only after reviewing the cloud role plan"
            report["checks"] = {"cloud_settings": "passed", "admin_access": "configured", "provisioning": "not_executed"}
            write_report(args.output, report)
            return 0

        generated_password = secrets.token_urlsafe(48)
        connect_args = {"connect_timeout": settings.database_connect_timeout, "sslmode": "verify-full"}
        if settings.cloud_database_ca_path:
            connect_args["sslrootcert"] = settings.cloud_database_ca_path
        with psycopg.connect(admin_url, password=admin_password, **connect_args) as connection:
            provision_runtime_role(connection, role, generated_password)
        password_file = Path(args.runtime_password_file).expanduser().resolve()
        password_file.parent.mkdir(parents=True, exist_ok=True)
        password_file.write_text(f"CLOUD_DATABASE_PASSWORD={generated_password}\n", encoding="utf-8")
        report["status"] = "provisioned"
        report["checks"] = {"cloud_settings": "passed", "admin_access": "passed", "provisioning": "passed"}
        report["runtime_password_file"] = str(password_file.relative_to(Path.cwd())) if password_file.is_relative_to(Path.cwd()) else "outside_project_ignored_path"
        report["next_action"] = "Load the ignored runtime password file into the reviewed cloud environment without printing it"
        write_report(args.output, report)
        return 0
    except Exception as error:
        report["blocker"] = safe_error(error)
        report["checks"] = {"provisioning": "failed_or_blocked"}
        write_report(args.output, report)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
