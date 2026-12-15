"""Rollback-only fictional cloud smoke test; never runs against local targets."""

from __future__ import annotations

import argparse
import uuid

from sqlalchemy import text

from scripts.cloud_database_common import base_report, cloud_settings, create_cloud_engine, dns_probe, load_requested_env, safe_error, write_report


class _RollbackOnly(Exception):
    pass


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--env-file")
    parser.add_argument("--confirm-cloud", action="store_true", help="Required before any rollback-only fictional INSERT")
    parser.add_argument("--output", default="reports/cloud_database_smoke_test_v1.json")
    args = parser.parse_args()
    report = base_report("16A-3")
    report["operation"] = "rollback_only_cloud_smoke_test"
    try:
        load_requested_env(args.env_file)
        settings = cloud_settings()
        report["checks"]["dns"] = dns_probe(settings)
        if not args.confirm_cloud:
            report["blocker"] = "Pass --confirm-cloud only after reviewing the rollback-only smoke-test scope"
            report["checks"]["connection"] = "not_attempted"
            write_report(args.output, report)
            return 2
        engine = create_cloud_engine(settings)
        fictional_id = uuid.uuid4()
        try:
            with engine.begin() as connection:
                connection.execute(
                    text("insert into public.users (id, email, password_hash, role, status) values (:id, :email, :password_hash, 'candidate', 'active')"),
                    {"id": fictional_id, "email": f"phase16a3-{fictional_id}@invalid.test", "password_hash": "phase16a3-rollback-only"},
                )
                connection.execute(text("update public.users set status='disabled' where id=:id"), {"id": fictional_id})
                connection.execute(text("select status from public.users where id=:id"), {"id": fictional_id}).scalar_one()
                connection.execute(text("delete from public.users where id=:id"), {"id": fictional_id})
                raise _RollbackOnly()
        except _RollbackOnly:
            pass
        with engine.connect() as connection:
            remaining = connection.execute(text("select count(*) from public.users where id=:id"), {"id": fictional_id}).scalar_one()
            schema_create = connection.execute(text("select has_schema_privilege(current_user, 'public', 'CREATE')")).scalar_one()
        engine.dispose()
        report["checks"].update({"tls_and_runtime_login": "passed", "insert": "passed", "update": "passed", "select": "passed", "delete": "passed", "rollback_only_crud": "passed" if remaining == 0 else "failed", "schema_create_denied": not schema_create})
        report["fictional_records_persisted"] = remaining != 0
        report["status"] = "passed" if remaining == 0 and not schema_create else "passed_with_permission_findings"
        write_report(args.output, report)
        return 0 if report["status"] == "passed" else 1
    except Exception as error:
        report["blocker"] = safe_error(error)
        report["checks"]["cloud_smoke_test"] = "failed_or_blocked"
        write_report(args.output, report)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
