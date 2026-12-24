"""Read-only Phase 17D storage recovery inventory.

This command does not copy, upload, delete, or rewrite any files.  It checks
whether database resume references that are missing from the configured local
resume root can be recovered by matching their recorded content hash and
size in explicitly approved local search roots.  File names, paths, resume
contents, and database row values are never written to the report.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import text

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORT = PROJECT_ROOT / "reports" / "phase17d_storage_recovery_v1.json"
sys.path.insert(0, str(PROJECT_ROOT))

from app.database.connection import build_engine
from scripts.phase17d_prepare_manifest import require_local_settings, safe_root, within_root


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().lower()


def file_hash_index(roots: list[Path]) -> tuple[set[tuple[str, int]], int, int, int]:
    """Return hash/size pairs and aggregate scan counts without paths."""
    pairs: set[tuple[str, int]] = set()
    file_count = 0
    total_bytes = 0
    scan_errors = 0
    seen: set[Path] = set()
    for root in roots:
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            try:
                resolved = path.resolve()
                if resolved in seen or not resolved.is_file():
                    continue
                seen.add(resolved)
                size = int(resolved.stat().st_size)
                pairs.add((sha256_file(resolved), size))
                file_count += 1
                total_bytes += size
            except (OSError, ValueError):
                scan_errors += 1
    return pairs, file_count, total_bytes, scan_errors


def inspect_resume_references(connection, configured_root: Path, known_pairs: set[tuple[str, int]]) -> dict[str, Any]:
    rows = connection.execute(
        text("SELECT storage_uri, content_sha256, file_size_bytes FROM public.resumes WHERE storage_uri IS NOT NULL")
    ).fetchall()
    missing = 0
    recoverable = 0
    direct_size_mismatch = 0
    direct_hash_mismatch = 0
    for storage_uri, expected_hash, expected_size in rows:
        uri = str(storage_uri or "")
        expected_hash_text = str(expected_hash or "").lower()
        expected_size_int = int(expected_size) if expected_size is not None else None
        candidate = (configured_root / Path(uri)).resolve()
        direct_exists = within_root(configured_root, candidate) and candidate.is_file()
        if not direct_exists:
            missing += 1
            if expected_hash_text and expected_size_int is not None and (expected_hash_text, expected_size_int) in known_pairs:
                recoverable += 1
            continue
        actual_size = int(candidate.stat().st_size)
        if expected_size_int is not None and actual_size != expected_size_int:
            direct_size_mismatch += 1
        if expected_hash_text and sha256_file(candidate) != expected_hash_text:
            direct_hash_mismatch += 1
    return {
        "database_reference_count": len(rows),
        "missing_file_references": missing,
        "recoverable_by_hash_and_size": recoverable,
        "unrecoverable_missing_references": max(missing - recoverable, 0),
        "direct_file_size_mismatches": direct_size_mismatch,
        "direct_content_hash_mismatches": direct_hash_mismatch,
        "paths_recorded": False,
        "content_recorded": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the read-only Phase 17D resume recovery inventory")
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument(
        "--search-root",
        action="append",
        default=[],
        help="additional repository-local directory to scan by content hash; may be repeated",
    )
    args = parser.parse_args()

    report: dict[str, Any] = {
        "phase": "17D-storage-recovery",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "blocked",
        "production_mutations_performed": False,
        "credentials_or_private_values_recorded": False,
        "paths_recorded": False,
        "content_recorded": False,
        "search_root_count": 0,
        "search_file_count": 0,
        "search_total_bytes": 0,
        "scan_error_count": 0,
        "resume_references": None,
        "manual_action": "No file is copied or uploaded. Resolve unrecoverable references from a protected source before storage migration.",
    }
    try:
        settings = require_local_settings()
        configured_root = safe_root(settings.resume_storage_root)
        additional_roots: list[Path] = []
        for raw_root in args.search_root:
            candidate = safe_root(raw_root)
            if not within_root(PROJECT_ROOT, candidate) or candidate == PROJECT_ROOT:
                raise RuntimeError("search_root_must_be_a_non_root_repository_path")
            if any(part.lower() in {".git", ".venv", "node_modules", ".tmp"} for part in candidate.relative_to(PROJECT_ROOT).parts):
                raise RuntimeError("search_root_contains_restricted_directory")
            additional_roots.append(candidate)
        scan_roots = [configured_root, *additional_roots]
        known_pairs, file_count, total_bytes, scan_errors = file_hash_index(scan_roots)
        engine = build_engine(settings)
        if engine is None:
            raise RuntimeError("phase17d_local_database_not_configured")
        with engine.connect() as connection:
            references = inspect_resume_references(connection, configured_root, known_pairs)
        report["status"] = "read_only_verified"
        report["resume_references"] = references
        report["search_root_count"] = len(scan_roots)
        report["search_file_count"] = file_count
        report["search_total_bytes"] = total_bytes
        report["scan_error_count"] = scan_errors
    except Exception as exc:  # sanitized category only
        message = str(exc).lower()
        if "authentication" in message or "password" in message:
            category = "local_database_authentication_failed"
        elif "connect" in message or "timeout" in message:
            category = "local_database_connectivity_failed"
        elif "search_root" in message:
            category = "search_root_validation_failed"
        else:
            category = "read_only_storage_inventory_failed"
        report["error"] = {"exception_type": type(exc).__name__, "category": category}

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"phase17d_storage_status={report['status']}")
    if report["resume_references"] is not None:
        refs = report["resume_references"]
        print(f"resume_missing={refs['missing_file_references']}")
        print(f"resume_recoverable_by_hash={refs['recoverable_by_hash_and_size']}")
        print(f"resume_unrecoverable_missing={refs['unrecoverable_missing_references']}")
    print(f"report={args.report}")
    print("credentials_and_private_values_printed=false")
    return 0 if report["status"] == "read_only_verified" else 2


if __name__ == "__main__":
    raise SystemExit(main())
