"""Prepare a local-only Phase 17D migration manifest.

This command never connects to Supabase, never writes application data, and
never records private row values. It is intentionally limited to the local
PostgreSQL source and local filesystem storage inventory.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from sqlalchemy import inspect, text
from sqlalchemy.exc import OperationalError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORT = PROJECT_ROOT / "reports" / "phase17d_migration_plan_v1.json"
DEFAULT_MANIFEST = PROJECT_ROOT / ".tmp" / "phase17d" / "migration_manifest_v1.json"
sys.path.insert(0, str(PROJECT_ROOT))

from app.config import Settings
from app.database.connection import build_engine

BUSINESS_ORDER = [
    "skills",
    "users",
    "candidate_profiles",
    "employer_profiles",
    "resumes",
    "resume_extractions",
    "resume_skills",
    "jobs",
    "job_skills",
    "applications",
    "match_results",
    "ranking_runs",
    "ranking_results",
    "anomaly_results",
    "skill_gap_results",
    "skill_gap_confirmations",
    "learning_roadmaps",
    "job_recommendations",
    "reports",
    "audit_logs",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_root(root_value: str, *, project_root: Path = PROJECT_ROOT) -> Path:
    root = Path(root_value)
    if not root.is_absolute():
        root = project_root / root
    return root.resolve()


def file_inventory(root: Path) -> dict[str, Any]:
    files = [path for path in root.rglob("*") if path.is_file()] if root.is_dir() else []
    sizes = [path.stat().st_size for path in files]
    extensions = Counter(path.suffix.lower() or "[none]" for path in files)
    hashes = Counter(sha256_file(path) for path in files)
    return {
        "root_exists": root.is_dir(),
        "file_count": len(files),
        "total_bytes": sum(sizes),
        "extension_counts": dict(sorted(extensions.items())),
        "duplicate_content_hash_groups": sum(count > 1 for count in hashes.values()),
        "duplicate_content_file_count": sum(count for count in hashes.values() if count > 1),
        "paths_recorded": False,
        "content_recorded": False,
    }


def within_root(root: Path, candidate: Path) -> bool:
    try:
        candidate.relative_to(root)
    except ValueError:
        return False
    return True


def storage_reference_check(connection, root: Path, query: str, *, report_uri: bool = False) -> dict[str, Any]:
    rows = connection.execute(text(query)).fetchall()
    missing = 0
    size_mismatch = 0
    hash_mismatch = 0
    referenced: set[str] = set()
    for row in rows:
        uri = str(row[0]) if row[0] is not None else ""
        expected_hash = str(row[1]) if len(row) > 1 and row[1] else ""
        expected_size = int(row[2]) if len(row) > 2 and row[2] is not None else None
        relative = Path(uri).name if report_uri else Path(uri)
        candidate = (root / relative).resolve()
        if not within_root(root, candidate) or not candidate.is_file():
            missing += 1
            continue
        referenced.add(candidate.relative_to(root).as_posix())
        actual_size = candidate.stat().st_size
        if expected_size is not None and actual_size != expected_size:
            size_mismatch += 1
        if expected_hash and sha256_file(candidate).lower() != expected_hash.lower():
            hash_mismatch += 1
    all_files = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()} if root.is_dir() else set()
    return {
        "database_reference_count": len(rows),
        "missing_file_references": missing,
        "file_size_mismatches": size_mismatch,
        "content_hash_mismatches": hash_mismatch,
        "unreferenced_file_count": len(all_files - referenced),
        "paths_recorded": False,
        "content_recorded": False,
    }


def quote_identifier(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def require_local_settings() -> Settings:
    settings = Settings.from_environment()
    if settings.database_target.strip().lower() != "local":
        raise RuntimeError("phase17d_source_must_use_database_target_local")
    selected = settings.resolved_database_url()
    parsed = urlsplit(selected.replace("postgresql+psycopg", "postgresql", 1))
    if parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise RuntimeError("phase17d_source_must_use_loopback_postgresql")
    settings.validate_database_target()
    return settings


def local_counts(connection, table_names: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for table_name in table_names:
        statement = text(f"SELECT count(*) FROM public.{quote_identifier(table_name)}")
        counts[table_name] = int(connection.execute(statement).scalar_one())
    return counts


def local_constraints(connection) -> dict[str, int]:
    return {
        "foreign_keys": int(
            connection.execute(
                text("SELECT count(*) FROM pg_constraint WHERE contype = 'f' AND connamespace = 'public'::regnamespace")
            ).scalar_one()
        ),
        "constraints": int(
            connection.execute(
                text("SELECT count(*) FROM pg_constraint WHERE connamespace = 'public'::regnamespace")
            ).scalar_one()
        ),
        "indexes": int(
            connection.execute(
                text("SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'public' AND c.relkind = 'i'")
            ).scalar_one()
        ),
        "rls_enabled_tables": int(
            connection.execute(
                text("SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'public' AND c.relkind = 'r' AND c.relrowsecurity")
            ).scalar_one()
        ),
    }


def build_manifest(settings: Settings) -> dict[str, Any]:
    engine = build_engine(settings)
    if engine is None:
        raise RuntimeError("phase17d_local_database_not_configured")
    resume_root = safe_root(settings.resume_storage_root)
    report_root = safe_root(settings.report_storage_root)
    with engine.connect() as connection:
        inspector = inspect(connection)
        table_names = sorted(inspector.get_table_names(schema="public"))
        counts = local_counts(connection, table_names)
        constraints = local_constraints(connection)
        resume_refs = storage_reference_check(
            connection,
            resume_root,
            "SELECT storage_uri, content_sha256, file_size_bytes FROM public.resumes WHERE storage_uri IS NOT NULL",
        )
        report_refs = storage_reference_check(
            connection,
            report_root,
            "SELECT storage_uri, content_sha256, file_size_bytes FROM public.reports WHERE storage_uri IS NOT NULL",
            report_uri=True,
        )
        alembic_revision = connection.execute(text("SELECT version_num FROM public.alembic_version LIMIT 1")).scalar_one_or_none()
        server_version = connection.execute(text("SELECT current_setting('server_version')")).scalar_one()

    ordered_tables = [table for table in BUSINESS_ORDER if table in table_names]
    ordered_tables.extend(table for table in table_names if table not in ordered_tables and table != "alembic_version")
    if "alembic_version" in table_names:
        ordered_tables.append("alembic_version")
    production = {}
    final_report = PROJECT_ROOT / "reports" / "phase17c_final_readiness_v1.json"
    if final_report.is_file():
        prior = json.loads(final_report.read_text(encoding="utf-8"))
        production = prior.get("production", {})

    return {
        "phase": "17D",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": {
            "database_target": "local",
            "database_name": settings.app_database_name,
            "server_version": str(server_version),
            "alembic_revision": str(alembic_revision),
            "table_count": len(table_names),
            "tables": table_names,
            "row_counts": counts,
            "catalog_counts": constraints,
            "credentials_or_rows_recorded": False,
        },
        "dependency_aware_insert_order": ordered_tables,
        "production_snapshot_from_prior_read_only_report": production,
        "local_storage": {
            "resumes": {
                "filesystem": file_inventory(resume_root),
                "references": resume_refs,
            },
            "reports": {
                "filesystem": file_inventory(report_root),
                "references": report_refs,
            },
            "private_files_uploaded": False,
            "storage_paths_recorded": False,
        },
        "account_activation": {
            "all_application_records_migrate": True,
            "automatic_activation": False,
            "automatic_auth_user_creation": False,
            "administrator_auto_activation": False,
            "disabled_accounts_reactivated": False,
            "refresh_sessions_migrated": False,
            "email_delivery_bulk_send": False,
            "ownership_verification_required": True,
        },
        "conflict_analysis": {
            "local_source_scanned": True,
            "production_row_level_scan": False,
            "primary_key_conflicts": "requires_production_read_only_comparison",
            "unique_key_conflicts": "requires_production_read_only_comparison",
            "merge_policy": "preserve_existing_production_rows; explicit UUID/provider-subject decisions only",
            "email_only_linking": False,
        },
        "security": {
            "tls": "verify-full required",
            "runtime_role": "scoped application role only",
            "migration_role": "separate controlled migration identity",
            "service_role_in_browser": False,
            "raw_private_data_recorded": False,
            "production_mutations_performed": False,
        },
        "migration_package": {
            "destination_project_ref": "webmgxidfqqiviconzhg",
            "destination_revision_before": "20261211_10",
            "destination_revision_after": "20261211_11",
            "source_revision": "20261211_11",
            "expected_final_public_tables": 24,
            "expected_final_public_columns": 230,
            "schema_operation": "apply reviewed additive email_auth_tokens migration in one transaction, then verify before recording revision",
            "data_operation": "dependency-aware UUID-preserving merge; existing destination rows win; conflicts abort and require explicit manifest",
            "identity_operation": "preserve existing Auth users and links; provider-subject decisions only; no email-only linking",
            "file_operation": "private Storage migration remains unexecuted until missing-file and bucket/RLS review passes",
            "refresh_session_operation": "exclude refresh_sessions and expired email tokens from migration",
        },
        "blockers": [
            "previously exposed server-only Auth key must be revoked and replaced",
            "production identity orphan requires explicit provider-subject disposition",
            "253 of 325 local resume references currently point to missing files",
            "storage bucket, plan-capacity, private-policy, and rollback approval remain outstanding",
            "production row-level conflict scan is not authorized in this preparation run",
            "hosted Auth/SMTP/redirect and leaked-password-protection snapshot remains required",
            "final execution approval and write-freeze confirmation are required",
        ],
        "decision": "NO-GO",
        "status": "preparation_manifest_created",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare the local-only Phase 17D migration manifest")
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args()
    settings = require_local_settings()
    try:
        result = build_manifest(settings)
    except OperationalError as exc:
        detail = str(exc).lower()
        if "password" in detail or "authentication" in detail or "fe_sendauth" in detail:
            print("phase17d_manifest_status=blocked_local_database_authentication")
            print("credentials_and_private_values_printed=false")
            return 2
        print(f"phase17d_manifest_status=blocked_local_database_connection exception_type={type(exc).__name__}")
        print("credentials_and_private_values_printed=false")
        return 2
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"phase17d_manifest_status={result['status']}")
    print(f"report={args.report}")
    print(f"protected_manifest={args.manifest}")
    print(f"source_table_count={result['source']['table_count']}")
    print(f"source_user_count={result['source']['row_counts'].get('users', 0)}")
    print("credentials_and_private_values_printed=false")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
