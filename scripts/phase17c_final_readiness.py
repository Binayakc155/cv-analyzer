"""Read-only Phase 17C final readiness evidence collector.

This script is intended for the authorized host account. It reads ignored
environment files in memory, performs read-only PostgreSQL catalog/aggregate
queries, and uses the Supabase Auth Admin API only to count/reconcile Auth
subjects. It never prints credentials, emails, UUIDs, tokens, rows, or file
contents. It never creates, updates, deletes, or migrates anything.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import psycopg


PROJECT_REF = "webmgxidfqqiviconzhg"
DEFAULT_AUTH_FILE_NAMES = (".env.cloud.auth-admin", ".env.cloud.admin")


def load_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("#", ";")) or "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if value or name not in values:
            values[name] = value
    return values


def required(values: dict[str, str], name: str) -> str:
    value = values.get(name, "").strip()
    if not value:
        raise RuntimeError(f"required_configuration_missing:{name}")
    return value


def parse_pg_uri(uri: str, fallback_password: str = "") -> dict[str, Any]:
    normalized = re.sub(r"^postgresql\+[^:]+://", "postgresql://", uri.strip(), flags=re.I)
    match = re.match(r"^postgres(?:ql)?://(?P<remainder>.+)$", normalized, flags=re.I)
    if not match:
        raise RuntimeError("invalid_postgresql_uri")
    remainder = match.group("remainder")
    at = remainder.rfind("@")
    if at < 1:
        raise RuntimeError("postgres_username_missing")
    user_info = remainder[:at]
    host_path = remainder[at + 1 :]
    if ":" in user_info:
        raw_user, raw_password = user_info.split(":", 1)
        password = urllib.parse.unquote(raw_password)
    else:
        raw_user, password = user_info, fallback_password
    if not raw_user:
        raise RuntimeError("postgres_username_missing")
    parsed = urllib.parse.urlsplit("postgresql://" + host_path)
    if not parsed.hostname or not parsed.path or parsed.path == "/":
        raise RuntimeError("incomplete_postgresql_uri")
    query = urllib.parse.parse_qs(parsed.query)
    # Preserve omission so callers can distinguish an absent mode from an
    # explicitly weaker production mode.  psycopg uses its normal default
    # when sslmode is omitted; production aggregation below forces
    # verify-full after validating the CA path.
    sslmode = query.get("sslmode", [""])[0]
    return {
        "host": parsed.hostname,
        "port": parsed.port or 5432,
        "user": urllib.parse.unquote(raw_user),
        "password": password,
        "dbname": parsed.path.lstrip("/"),
        "sslmode": sslmode,
        "sslrootcert": query.get("sslrootcert", [""])[0],
    }


def connect_read_only(target: dict[str, Any], ca_path: str = "") -> psycopg.Connection:
    kwargs = dict(target)
    kwargs.pop("sslrootcert", None)
    if not kwargs.get("sslmode"):
        kwargs.pop("sslmode", None)
    if ca_path:
        kwargs["sslrootcert"] = str(Path(ca_path).resolve())
    kwargs["connect_timeout"] = 15
    kwargs["options"] = "-c default_transaction_read_only=on"
    connection = psycopg.connect(**kwargs)
    # psycopg starts an implicit transaction for SET. Commit that setup
    # transaction, then explicitly begin the transaction used by callers.
    # This matters with Supavisor/pooler connections: checking the setting
    # before BEGIN can still report the default transaction state.
    connection.execute("SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY")
    connection.commit()
    connection.execute("BEGIN READ ONLY")
    mode = connection.execute("SHOW transaction_read_only").fetchone()
    if not mode or str(mode[0]).lower() != "on":
        connection.rollback()
        connection.close()
        raise RuntimeError("read_only_transaction_not_enforced")
    return connection


def production_connection_config(
    cloud_env: dict[str, str], *, expected_project_ref: str = ""
) -> tuple[dict[str, Any], str]:
    """Build the verified production target and CA configuration once.

    Phase 17C and later read-only tools must use this same parser and TLS
    policy.  The protected database URI may intentionally omit SUPABASE_URL;
    in that case the project-scoped pooler username is used only as a target
    assertion.  No credential value is returned to callers' reports.
    """
    uri = cloud_env.get("SUPABASE_ADMIN_DATABASE_URI") or cloud_env.get("CLOUD_DATABASE_URL", "")
    target = parse_pg_uri(required({"production_uri": uri}, "production_uri"))
    configured_sslmode = target["sslmode"].lower()
    if configured_sslmode not in ("", "verify-full"):
        raise RuntimeError("production_tls_verify_full_required")
    project_url = cloud_env.get("SUPABASE_URL", "").strip()
    if expected_project_ref and expected_project_ref not in (project_url or target.get("user", "")):
        raise RuntimeError("supabase_project_mismatch")
    if target["host"].lower() in {"localhost", "127.0.0.1", "::1"}:
        raise RuntimeError("production_target_must_not_be_loopback")
    ca = (
        cloud_env.get("CLOUD_DATABASE_CA_PATH")
        or cloud_env.get("SUPABASE_DATABASE_CA_PATH", "")
        or target.get("sslrootcert", "")
    )
    if not ca or not Path(ca).expanduser().is_file():
        raise RuntimeError("production_ca_certificate_missing")
    target["sslmode"] = "verify-full"
    return target, str(Path(ca).expanduser())


def scalar(connection: psycopg.Connection, query: str, *params: Any) -> Any:
    with connection.cursor() as cursor:
        cursor.execute(query, params)
        row = cursor.fetchone()
    return None if row is None else row[0]


def rows(connection: psycopg.Connection, query: str, *params: Any) -> list[tuple[Any, ...]]:
    with connection.cursor() as cursor:
        cursor.execute(query, params)
        return list(cursor.fetchall())


def orphan_identity_diagnostics(
    connection: psycopg.Connection,
    mappings: list[tuple[Any, ...]],
    current_auth_ids: set[str],
) -> dict[str, Any]:
    """Return aggregate diagnostics for stale subject mappings only.

    Provider subjects and application UUIDs are used only in memory and are
    never written to the report. The catalog query discovers dependent foreign
    keys without selecting business rows.
    """
    orphan_rows = [
        (str(provider), str(subject), str(application_user_id))
        for provider, subject, application_user_id in mappings
        if str(subject) not in current_auth_ids
    ]
    provider_counts = Counter(provider for provider, _subject, _app_id in orphan_rows)
    role_counts: Counter[str] = Counter()
    status_counts: Counter[str] = Counter()
    missing_application_users = 0
    orphan_application_ids = [application_user_id for _provider, _subject, application_user_id in orphan_rows]
    for application_user_id in orphan_application_ids:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT role::text, status::text FROM public.users WHERE id = %s",
                (application_user_id,),
            )
            account = cursor.fetchone()
        if account is None:
            missing_application_users += 1
            continue
        role_counts[str(account[0])] += 1
        status_counts[str(account[1])] += 1

    foreign_keys = rows(
        connection,
        """
        SELECT child_ns.nspname, child_table.relname, child_attr.attname
        FROM pg_constraint con
        JOIN pg_class child_table ON child_table.oid = con.conrelid
        JOIN pg_namespace child_ns ON child_ns.oid = child_table.relnamespace
        JOIN LATERAL unnest(con.conkey) WITH ORDINALITY AS child_key(attnum, ord) ON TRUE
        JOIN pg_attribute child_attr
          ON child_attr.attrelid = con.conrelid
         AND child_attr.attnum = child_key.attnum
        JOIN LATERAL unnest(con.confkey) WITH ORDINALITY AS parent_key(attnum, ord)
          ON parent_key.ord = child_key.ord
        WHERE con.contype = 'f'
          AND con.confrelid = 'public.users'::regclass
          AND child_ns.nspname = 'public'
        ORDER BY child_table.relname, child_attr.attname
        """,
    )
    dependent_counts: list[dict[str, Any]] = []
    for schema_name, table_name, column_name in foreign_keys:
        quoted_table = '"' + str(table_name).replace('"', '""') + '"'
        quoted_column = '"' + str(column_name).replace('"', '""') + '"'
        total = 0
        accounts_with_rows = 0
        for application_user_id in orphan_application_ids:
            with connection.cursor() as cursor:
                cursor.execute(
                    f"SELECT count(*) FROM public.{quoted_table} WHERE {quoted_column} = %s",
                    (application_user_id,),
                )
                count = int(cursor.fetchone()[0] or 0)
            total += count
            accounts_with_rows += int(count > 0)
        if total:
            dependent_counts.append(
                {
                    "table": f"{schema_name}.{table_name}",
                    "foreign_key_column": str(column_name),
                    "rows_referencing_orphan_accounts": total,
                    "orphan_accounts_with_rows": accounts_with_rows,
                }
            )
    return {
        "orphan_mapping_count": len(orphan_rows),
        "provider_counts": dict(sorted(provider_counts.items())),
        "application_role_counts": dict(sorted(role_counts.items())),
        "application_status_counts": dict(sorted(status_counts.items())),
        "mapping_application_user_missing_count": missing_application_users,
        "dependent_foreign_keys_checked": len(foreign_keys),
        "dependent_record_counts": dependent_counts,
        "current_project_auth_match": False,
        "cross_project_subject_check": "not_verifiable_without_authorized_access_to_another_project",
        "deleted_auth_identity_origin_check": "not_verifiable_from_current_project; stale-subject origin remains undetermined",
        "raw_subjects_recorded": False,
        "raw_application_ids_recorded": False,
    }


def aggregate_local(local_env: dict[str, str]) -> dict[str, Any]:
    target = parse_pg_uri(required(local_env, "DATABASE_URL"), local_env.get("POSTGRES_APP_PASSWORD", ""))
    ca = local_env.get("DATABASE_CA_PATH", "")
    with connect_read_only(target, ca) as connection:
        connection.execute("SELECT 1")
        total = int(scalar(connection, "SELECT count(*) FROM public.users") or 0)
        role_rows = rows(connection, "SELECT role, count(*) FROM public.users GROUP BY role ORDER BY role")
        status_rows = rows(connection, "SELECT status, count(*) FROM public.users GROUP BY status ORDER BY status")
        password_rows = rows(
            connection,
            "SELECT (password_hash IS NOT NULL), count(*) FROM public.users GROUP BY (password_hash IS NOT NULL) ORDER BY 1",
        )
        known_seed = int(
            scalar(
                connection,
                """
                SELECT count(*)
                FROM public.users u
                LEFT JOIN public.candidate_profiles cp ON cp.user_id = u.id
                LEFT JOIN public.employer_profiles ep ON ep.user_id = u.id
                WHERE (u.email = %s AND u.role = 'candidate' AND cp.display_name = 'Fictional Candidate')
                   OR (u.email = %s AND u.role = 'employer' AND ep.organization_name = 'Fictional Labs')
                """,
                "fictional.candidate@example.invalid",
                "fictional.employer@example.invalid",
            )
            or 0
        )
        mapped = int(scalar(connection, "SELECT count(DISTINCT application_user_id) FROM public.supabase_identity_links") or 0)
        overlap = int(
            scalar(
                connection,
                """
                SELECT count(DISTINCT u.id)
                FROM public.users u
                JOIN public.supabase_identity_links l ON l.application_user_id = u.id
                LEFT JOIN public.candidate_profiles cp ON cp.user_id = u.id
                LEFT JOIN public.employer_profiles ep ON ep.user_id = u.id
                WHERE (u.email = %s AND u.role = 'candidate' AND cp.display_name = 'Fictional Candidate')
                   OR (u.email = %s AND u.role = 'employer' AND ep.organization_name = 'Fictional Labs')
                """,
                "fictional.candidate@example.invalid",
                "fictional.employer@example.invalid",
            )
            or 0
        )
        source_columns = [
            row[0]
            for row in rows(
                connection,
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name IN ('users', 'candidate_profiles', 'employer_profiles', 'resumes')
                  AND (column_name ILIKE '%%source%%' OR column_name ILIKE '%%import%%' OR column_name ILIKE '%%seed%%')
                ORDER BY table_name, ordinal_position
                """,
            )
        ]
        resume_users = int(
            scalar(
                connection,
                "SELECT count(DISTINCT cp.user_id) FROM public.resumes r JOIN public.candidate_profiles cp ON cp.id = r.candidate_id",
            )
            or 0
        )
        candidate_profiles = int(scalar(connection, "SELECT count(*) FROM public.candidate_profiles") or 0)
        employer_profiles = int(scalar(connection, "SELECT count(*) FROM public.employer_profiles") or 0)
        app_revision = scalar(connection, "SELECT version_num FROM public.alembic_version LIMIT 1")
        version = scalar(connection, "SELECT current_setting('server_version')")

    classified = known_seed + mapped - overlap
    return {
        "connection": {"target": "local", "server_version": version, "alembic_revision": app_revision},
        "users": {
            "total": total,
            "by_role": {str(role): int(count) for role, count in role_rows},
            "by_status": {str(status): int(count) for status, count in status_rows},
            "password_hash_present": sum(int(count) for present, count in password_rows if present),
            "password_hash_absent": sum(int(count) for present, count in password_rows if not present),
            "candidate_profile_users": candidate_profiles,
            "employer_profile_users": employer_profiles,
            "users_with_resumes": resume_users,
            "identity_mapped_users": mapped,
        },
        "classification": {
            "known_repository_seed_records": known_seed,
            "known_repository_seed_basis": "seed_database.py exact fictional records plus role/profile fields; not email-only",
            "identity_mapped_records": mapped,
            "known_seed_and_identity_overlap": overlap,
            "records_classifiable_by_available_provenance": classified,
            "records_without_source_provenance": max(total - classified, 0),
            "training_or_evaluation_users_identifiable": 0,
            "reason_unclassified": "The application users schema has no source/import/seed provenance columns; training and evaluation datasets are separate repository artifacts.",
            "source_like_columns_found": source_columns,
        },
    }
def auth_admin_users(supabase_url: str, admin_key: str) -> tuple[list[dict[str, Any]], int]:
    users: list[dict[str, Any]] = []
    page = 1
    page_size = 1000
    while True:
        query = urllib.parse.urlencode({"page": page, "per_page": page_size})
        request = urllib.request.Request(
            f"{supabase_url.rstrip('/')}/auth/v1/admin/users?{query}",
            headers={"apikey": admin_key, "Authorization": f"Bearer {admin_key}", "Accept": "application/json"},
            method="GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                status = int(response.status)
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"auth_admin_http_{exc.code}") from None
        except (urllib.error.URLError, TimeoutError) as exc:
            raise RuntimeError(f"auth_admin_network:{type(exc).__name__}") from None
        if status != 200:
            raise RuntimeError(f"auth_admin_http_{status}")
        page_users = payload.get("users", []) if isinstance(payload, dict) else payload
        if not isinstance(page_users, list):
            raise RuntimeError("auth_admin_invalid_users_response")
        users.extend(user for user in page_users if isinstance(user, dict))
        if len(page_users) < page_size:
            return users, status
        page += 1


def aggregate_production(cloud_env: dict[str, str], auth_env: dict[str, str]) -> dict[str, Any]:
    supabase_url = auth_env.get("SUPABASE_URL") or f"https://{PROJECT_REF}.supabase.co"
    if PROJECT_REF not in supabase_url:
        raise RuntimeError("supabase_project_mismatch")
    admin_key = auth_env.get("SUPABASE_AUTH_ADMIN_KEY") or auth_env.get("SUPABASE_SERVICE_ROLE_KEY", "")
    admin_key = required({"admin_key": admin_key}, "admin_key")
    auth_users, auth_http_status = auth_admin_users(supabase_url, admin_key)
    auth_ids = {str(item.get("id")) for item in auth_users if item.get("id")}
    auth_confirmed = sum(1 for item in auth_users if item.get("email_confirmed_at") or item.get("confirmed_at"))
    auth_banned = sum(1 for item in auth_users if item.get("banned_until"))

    target, ca = production_connection_config(cloud_env)
    with connect_read_only(target, ca) as connection:
        db_counts = {
            "users": int(scalar(connection, "SELECT count(*) FROM public.users") or 0),
            "identity_links": int(scalar(connection, "SELECT count(*) FROM public.supabase_identity_links") or 0),
            "candidate_profiles": int(scalar(connection, "SELECT count(*) FROM public.candidate_profiles") or 0),
            "employer_profiles": int(scalar(connection, "SELECT count(*) FROM public.employer_profiles") or 0),
            "alembic_revision": scalar(connection, "SELECT version_num FROM public.alembic_version LIMIT 1"),
            "server_version": scalar(connection, "SELECT current_setting('server_version')"),
        }
        mappings = rows(connection, "SELECT provider, provider_subject, application_user_id::text FROM public.supabase_identity_links")
        duplicate_subjects = int(
            scalar(
                connection,
                "SELECT count(*) FROM (SELECT provider, provider_subject FROM public.supabase_identity_links GROUP BY provider, provider_subject HAVING count(*) > 1) duplicate_groups",
            )
            or 0
        )
        duplicate_apps = int(
            scalar(
                connection,
                "SELECT count(*) FROM (SELECT provider, application_user_id FROM public.supabase_identity_links GROUP BY provider, application_user_id HAVING count(*) > 1) duplicate_groups",
            )
            or 0
        )
        users_without_link = int(
            scalar(
                connection,
                "SELECT count(*) FROM public.users u LEFT JOIN public.supabase_identity_links l ON l.application_user_id = u.id WHERE l.application_user_id IS NULL",
            )
            or 0
        )

        orphan_diagnostics = orphan_identity_diagnostics(connection, mappings, auth_ids)

    supabase_mapping_subjects = {str(subject) for provider, subject, _app_id in mappings if provider == "supabase"}
    mapped_auth = auth_ids & supabase_mapping_subjects
    return {
        "auth_api": {
            "http_status": auth_http_status,
            "auth_users": len(auth_users),
            "confirmed_auth_users": auth_confirmed,
            "banned_auth_users": auth_banned,
        },
        "database": db_counts,
        "identity_reconciliation": {
            "supabase_identity_links": len(supabase_mapping_subjects),
            "mapped_auth_users": len(mapped_auth),
            "unmapped_auth_users": len(auth_ids - mapped_auth),
            "links_without_auth_user": len(supabase_mapping_subjects - auth_ids),
            "application_users_without_identity_link": users_without_link,
            "duplicate_identity_groups": duplicate_subjects,
            "duplicate_application_mapping_groups": duplicate_apps,
            "provider_subjects_compared_in_memory": True,
            "raw_subjects_recorded": False,
            "orphan_identity": orphan_diagnostics,
        },
    }


def file_sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only Phase 17C final readiness evidence collector")
    parser.add_argument("--project-root", default="", help="repository root; defaults to the parent of scripts/")
    parser.add_argument("--local-only", action="store_true", help="collect local aggregate classification only")
    parser.add_argument("--with-production", action="store_true", help="also reconcile production Auth and DB read-only")
    parser.add_argument("--report", default="reports/phase17c_final_readiness_v1.json")
    args = parser.parse_args()

    root = Path(args.project_root).resolve() if args.project_root else Path(__file__).resolve().parents[1]
    local_env = load_env(root / ".env")
    report: dict[str, Any] = {
        "phase": "17C-final-readiness",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "production_mutations_performed": False,
        "credentials_or_tokens_recorded": False,
        "status": "blocked",
        "local": None,
        "production": None,
        "errors": [],
        "repository_evidence": {
            "seed_script": "scripts/seed_database.py",
            "seed_script_sha256": file_sha256(root / "scripts/seed_database.py"),
            "application_user_schema_has_explicit_provenance": False,
            "classification_is_not_email_only": True,
        },
    }
    try:
        report["local"] = aggregate_local(local_env)
    except Exception as exc:  # sanitized type/category only
        report["errors"].append({"scope": "local", "exception_type": type(exc).__name__, "category": str(exc)})

    if args.with_production:
        try:
            cloud_env = load_env(root / ".env.cloud.admin")
            auth_env: dict[str, str] = {}
            for file_name in DEFAULT_AUTH_FILE_NAMES:
                path = root / file_name
                if path.is_file():
                    auth_env.update(load_env(path))
            report["production"] = aggregate_production(cloud_env, auth_env)
        except Exception as exc:  # sanitized type/category only
            report["errors"].append({"scope": "production", "exception_type": type(exc).__name__, "category": str(exc)})

    if report["local"] is not None and (not args.with_production or report["production"] is not None):
        report["status"] = "read_only_verified"
    report_path = root / args.report
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"phase17c_final_readiness_status={report['status']}")
    print(f"report={report_path.relative_to(root)}")
    print(f"production_mutations_performed={str(report['production_mutations_performed']).lower()}")
    if report["local"] is not None:
        print(f"local_user_count={report['local']['users']['total']}")
    if report["production"] is not None:
        reconciliation = report["production"]["identity_reconciliation"]
        print(f"production_auth_unmapped_count={reconciliation['unmapped_auth_users']}")
    if report["errors"]:
        print(f"sanitized_error_count={len(report['errors'])}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
