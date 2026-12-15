"""Read-only Supabase runtime/schema verification for Phase 16A-3."""

from __future__ import annotations

import argparse
import importlib

from sqlalchemy import text

from scripts.cloud_database_common import base_report, cloud_settings, create_cloud_engine, dns_probe, load_requested_env, safe_error, write_report


EXPECTED_TABLES = {
    "users", "refresh_sessions", "candidate_profiles", "employer_profiles", "resumes",
    "resume_extractions", "skills", "resume_skills", "jobs", "job_skills", "applications",
    "match_results", "ranking_runs", "ranking_results", "anomaly_results", "job_recommendations",
    "skill_gap_results", "skill_gap_confirmations", "learning_roadmaps", "reports", "audit_logs",
}


def _expected_columns() -> dict[str, set[str]]:
    importlib.import_module("app.models")
    from app.database.session import Base
    return {name: set(table.columns.keys()) for name, table in Base.metadata.tables.items()}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--env-file")
    parser.add_argument("--output", default="reports/cloud_schema_equivalence_v1.json")
    args = parser.parse_args()
    report = base_report("16A-3")
    report["operation"] = "read_only_cloud_schema_verification"
    try:
        load_requested_env(args.env_file)
        settings = cloud_settings()
        report["checks"]["dns"] = dns_probe(settings)
        if report["checks"]["dns"].get("status") != "passed":
            report["blocker"] = "Cloud database DNS resolution failed"
            write_report(args.output, report)
            return 1
        engine = create_cloud_engine(settings)
        with engine.connect() as connection:
            identity = connection.execute(text("select current_user, current_database(), current_setting('server_version')")).one()
            actual_table_names = {
                row[0] for row in connection.execute(text("select table_name from information_schema.tables where table_schema='public'"))
            }
            app_table_names = actual_table_names - {"alembic_version"}
            app_tables = len(app_table_names)
            total_tables = len(actual_table_names)
            actual_columns = {}
            for table_name in app_table_names:
                actual_columns[table_name] = {
                    row[0] for row in connection.execute(
                        text("select column_name from information_schema.columns where table_schema='public' and table_name=:table_name"),
                        {"table_name": table_name},
                    )
                }
            foreign_keys = connection.execute(text("select count(*) from information_schema.table_constraints where constraint_schema='public' and constraint_type='FOREIGN KEY'")).scalar_one()
            indexes = connection.execute(text("select count(*) from pg_indexes where schemaname='public'")).scalar_one()
            revision = connection.execute(text("select version_num from public.alembic_version limit 1")).scalar_one_or_none()
            role_flags = connection.execute(text("select rolsuper, rolbypassrls, rolcreaterole, rolcreatedb, rolcanlogin from pg_roles where rolname=current_user")).one()
            create_privilege = connection.execute(text("select has_schema_privilege(current_user, 'public', 'CREATE')")).scalar_one()
            rls_tables = connection.execute(text("select count(*) from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname='public' and c.relkind='r' and c.relrowsecurity")).scalar_one()
            policy_count = connection.execute(text("select count(*) from pg_policies where schemaname='public'")).scalar_one()
            public_grants = connection.execute(text("""
                select count(*) from information_schema.role_table_grants
                where table_schema='public' and grantee in ('anon', 'authenticated', 'public', 'service_role')
            """)).scalar_one()
        engine.dispose()
        report["identity"] = {"role": identity[0], "database": identity[1], "server_version": identity[2]}
        expected_columns = _expected_columns()
        missing_tables = sorted(EXPECTED_TABLES - app_table_names)
        extra_tables = sorted(app_table_names - EXPECTED_TABLES)
        column_differences = {
            table: {"missing": sorted(expected_columns.get(table, set()) - actual_columns.get(table, set())), "extra": sorted(actual_columns.get(table, set()) - expected_columns.get(table, set()))}
            for table in sorted(EXPECTED_TABLES | app_table_names)
            if expected_columns.get(table, set()) != actual_columns.get(table, set())
        }
        report["observed_schema"] = {"application_tables": app_tables, "total_tables": total_tables, "foreign_keys": foreign_keys, "indexes": indexes, "alembic_revision": revision, "rls_enabled_tables": rls_tables, "rls_policy_count": policy_count, "unauthorized_data_api_grants": public_grants, "missing_tables": missing_tables, "extra_tables": extra_tables, "column_differences": column_differences}
        report["runtime_role_security"] = {"superuser": role_flags[0], "bypass_rls": role_flags[1], "create_role": role_flags[2], "create_database": role_flags[3], "can_login": role_flags[4], "schema_create_privilege": create_privilege}
        report["expected_baseline"] = {"application_tables": 21, "total_tables": 22, "foreign_keys": 35, "indexes": 81, "rls_enabled_tables": 22, "alembic_revision": "20261208_09", "unauthorized_data_api_grants": 0}
        passed = app_tables == 21 and total_tables == 22 and foreign_keys == 35 and indexes == 81 and revision == "20261208_09" and rls_tables == 22 and public_grants == 0 and not missing_tables and not extra_tables and not column_differences and not role_flags[0] and not role_flags[1] and not role_flags[2] and not role_flags[3] and role_flags[4] and not create_privilege
        report["status"] = "passed" if passed else "passed_with_discrepancies"
        write_report(args.output, report)
        return 0 if passed else 1
    except Exception as error:
        report["blocker"] = safe_error(error)
        report["checks"]["cloud_connection"] = "failed_or_blocked"
        write_report(args.output, report)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
