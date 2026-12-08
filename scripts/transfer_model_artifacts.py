"""Resumable, checksum-verified transfer of the approved Phase 12A3 artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path


EXTRA_FILES = (
    "models/skill_gap_v2/skill_gap.py",
    "models/skill_gap_v1/skill_gap.py",
)


def digest(path: Path, chunk_size: int = 8 * 1024 * 1024) -> tuple[int, str]:
    total = 0
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            total += len(chunk)
            hasher.update(chunk)
    return total, hasher.hexdigest()


def safe_destination(root: Path, relative: str) -> Path:
    path = (root / Path(relative)).resolve()
    if root.resolve() not in path.parents:
        raise ValueError(f"Unsafe destination path: {relative}")
    return path


def copy_resumable(source: Path, destination: Path, total_size: int, copied_before: int) -> int:
    part = destination.with_name(destination.name + ".part")
    part.parent.mkdir(parents=True, exist_ok=True)
    offset = part.stat().st_size if part.exists() else 0
    if offset > total_size:
        raise RuntimeError(f"Partial file is larger than source: {part}")
    if offset:
        print(f"  RESUME {offset:,}/{total_size:,} bytes")
    mode = "ab" if offset else "wb"
    with source.open("rb") as src, part.open(mode) as dst:
        src.seek(offset)
        while True:
            chunk = src.read(8 * 1024 * 1024)
            if not chunk:
                break
            dst.write(chunk)
            copied_before += len(chunk)
            print(f"  progress: {copied_before:,} bytes cumulative", flush=True)
    os.replace(part, destination)
    return copied_before


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    planned = list(plan["files"])
    extras = []
    for relative in EXTRA_FILES:
        source = args.source / Path(relative)
        size = source.stat().st_size
        extras.append({"path": relative, "size_bytes": size, "sha256": None, "additional_dependency": True})
    entries = planned + extras
    expected_bytes = sum(int(item["size_bytes"]) for item in entries)
    report = {
        "schema_version": "0.1",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "source": str(args.source.resolve()),
        "destination": str(args.destination.resolve()),
        "plan_path": str(args.plan.resolve()),
        "planned_file_count": len(planned),
        "additional_dependency_count": len(extras),
        "file_count": len(entries),
        "expected_total_bytes": expected_bytes,
        "copied_bytes": 0,
        "entries": [],
        "errors": [],
        "conflicts": [],
    }
    args.destination.mkdir(parents=True, exist_ok=True)
    copied_bytes = 0

    for index, item in enumerate(entries, start=1):
        relative = item["path"]
        source = (args.source / Path(relative)).resolve()
        destination = safe_destination(args.destination, relative)
        result = {"path": relative, "source": str(source), "destination": str(destination), "status": "pending"}
        print(f"[{index}/{len(entries)}] {relative}", flush=True)
        try:
            if not source.is_file():
                raise FileNotFoundError(source)
            source_size, source_sha = digest(source)
            result.update({"source_size_bytes": source_size, "source_sha256": source_sha})
            if source_size != int(item["size_bytes"]):
                raise RuntimeError(f"source size mismatch: expected {item['size_bytes']}, got {source_size}")
            expected_sha = item.get("sha256")
            if expected_sha and source_sha.lower() != expected_sha.lower():
                raise RuntimeError("source SHA-256 differs from the export plan")

            if destination.exists():
                destination_size, destination_sha = digest(destination)
                result.update({"destination_size_bytes": destination_size, "destination_sha256": destination_sha})
                if destination_size == source_size and destination_sha == source_sha:
                    result["status"] = "skipped_existing_verified"
                    copied_bytes += destination_size
                    report["entries"].append(result)
                    print(f"  SKIP verified; cumulative verified bytes: {copied_bytes:,}", flush=True)
                    continue
                result["status"] = "conflict_existing_different_checksum"
                report["conflicts"].append(result)
                report["entries"].append(result)
                print("  CONFLICT existing destination differs; not overwritten", flush=True)
                continue

            copied_bytes = copy_resumable(source, destination, source_size, copied_bytes)
            destination_size, destination_sha = digest(destination)
            result.update({"destination_size_bytes": destination_size, "destination_sha256": destination_sha})
            if destination_size != source_size or destination_sha != source_sha:
                raise RuntimeError("destination verification failed")
            result["status"] = "copied_verified"
            print(f"  VERIFIED; cumulative bytes: {copied_bytes:,}", flush=True)
        except Exception as exc:  # report each file and continue to expose all issues
            result["status"] = "error"
            result["error"] = f"{type(exc).__name__}: {exc}"
            report["errors"].append(result)
            print(f"  ERROR {result['error']}", file=sys.stderr, flush=True)
        report["entries"].append(result)

    report["copied_bytes"] = copied_bytes
    report["completed_at"] = datetime.now(timezone.utc).isoformat()
    report["verified_count"] = sum(
        entry["status"] in {"copied_verified", "skipped_existing_verified"} for entry in report["entries"]
    )
    report["transfer_verified"] = (
        report["verified_count"] == report["file_count"]
        and not report["errors"]
        and not report["conflicts"]
    )
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("file_count", "expected_total_bytes", "verified_count", "transfer_verified", "errors", "conflicts")}, indent=2))
    return 0 if report["transfer_verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
