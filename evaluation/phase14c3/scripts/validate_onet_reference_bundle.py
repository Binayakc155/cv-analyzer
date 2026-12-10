"""Validate the bounded O*NET reference bundle without loading it into a model."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate(manifest_path: Path, prepared_report_path: Path) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    raw_dir = manifest_path.parent.parent / "raw"
    errors: list[str] = []
    total_bytes = 0
    for table in manifest.get("tables", []):
        path = raw_dir / table["filename"]
        if not path.is_file():
            errors.append(f"missing:{path}")
            continue
        actual_size = path.stat().st_size
        actual_hash = sha256(path)
        total_bytes += actual_size
        if actual_size != table["bytes"]:
            errors.append(f"size:{table['filename']}:{actual_size}!={table['bytes']}")
        if actual_hash != table["sha256"]:
            errors.append(f"sha256:{table['filename']}")
    if total_bytes != manifest.get("total_bytes"):
        errors.append(f"total_bytes:{total_bytes}!={manifest.get('total_bytes')}")
    if manifest.get("human_labels") or manifest.get("evaluation_eligible"):
        errors.append("reference bundle cannot contain human/evaluation labels")

    prepared = json.loads(prepared_report_path.read_text(encoding="utf-8"))
    if prepared.get("status") != "passed":
        errors.append("prepared report is not passed")
    if prepared.get("evaluation_eligible_records") != 0:
        errors.append("prepared reference records cannot be evaluation eligible")

    return {
        "status": "passed" if not errors else "failed",
        "files_checked": len(manifest.get("tables", [])),
        "total_bytes": total_bytes,
        "prepared_records": prepared.get("prepared_records"),
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--prepared-report", type=Path, required=True)
    args = parser.parse_args()
    result = validate(args.manifest, args.prepared_report)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
