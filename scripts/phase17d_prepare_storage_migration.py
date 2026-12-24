"""Prepare a private Supabase Storage migration without uploading anything.

The default mode is deliberately plan-only. It reads the local database and
filesystem, records aggregate counts and checksum/size mismatches, and refuses
to contact Supabase or copy private files. The future execution step must use a
server-side migration identity and the reviewed private-bucket policies.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import text

from app.database.connection import build_engine
from app.config import get_settings
from app.storage.resume_storage import resolve_storage_path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORT = PROJECT_ROOT / "reports" / "phase17d_storage_migration_plan_v1.json"


def _sha256(path: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _inventory(connection, table: str) -> dict[str, int]:
    rows = connection.execute(
        text(f"SELECT storage_uri, content_sha256, file_size_bytes FROM public.{table} WHERE storage_uri IS NOT NULL")
    ).fetchall()
    available = 0
    missing = 0
    hash_mismatch = 0
    size_mismatch = 0
    for storage_uri, expected_hash, expected_size in rows:
        try:
            path = resolve_storage_path(str(storage_uri)) if table == "resumes" else (Path(get_settings().report_storage_root) / Path(str(storage_uri)).name).resolve()
            if not path.is_file():
                raise FileNotFoundError
            available += 1
            if expected_size is not None and path.stat().st_size != int(expected_size):
                size_mismatch += 1
            if expected_hash and _sha256(path) != str(expected_hash).lower():
                hash_mismatch += 1
        except (FileNotFoundError, OSError, ValueError):
            missing += 1
    return {
        "database_reference_count": len(rows),
        "available_file_count": available,
        "missing_file_count": missing,
        "content_hash_mismatch_count": hash_mismatch,
        "file_size_mismatch_count": size_mismatch,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare a plan-only private Storage migration")
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    report: dict[str, Any] = {
        "phase": "17D-storage-migration-preparation",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "blocked_plan_only",
        "production_mutations_performed": False,
        "cloud_storage_mutations_performed": False,
        "credentials_or_private_paths_recorded": False,
        "bucket": {
            "required_access": "private",
            "required_policy_basis": "explicit owner/application-sharing checks on storage.objects",
            "public_downloads_allowed": False,
            "signed_url_ttl_seconds": 300,
        },
        "rollback": {
            "source_files_retained_until_verification": True,
            "delete_source_files": False,
            "database_rows_changed": False,
        },
        "manual_action": "Create/review the private buckets and storage.objects policies in the production dashboard before any upload run.",
    }
    try:
        settings = get_settings()
        settings.validate_database_target(require_runtime_password=False)
        if settings.database_target.strip().lower() not in {"local", "test"}:
            raise RuntimeError("storage_plan_requires_local_or_test_database")
        engine = build_engine(settings)
        with engine.connect() as connection:
            report["resumes"] = _inventory(connection, "resumes")
            report["reports"] = _inventory(connection, "reports")
        if report["resumes"]["missing_file_count"] or report["reports"]["missing_file_count"]:
            report["status"] = "blocked_missing_source_files"
    except Exception as exc:
        report["error"] = {"exception_type": type(exc).__name__, "category": "storage_plan_failed"}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"phase17d_storage_plan_status={report['status']}")
    print(f"report={args.report}")
    print("cloud_storage_mutations_performed=false")
    print("credentials_and_private_paths_recorded=false")
    return 0 if report["status"] in {"blocked_plan_only", "blocked_missing_source_files"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
