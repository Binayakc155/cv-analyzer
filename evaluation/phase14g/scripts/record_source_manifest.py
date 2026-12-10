"""Record metadata for an already approved local source without copying or downloading it."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.resolve()
    if not source.exists() or not source.is_file():
        raise SystemExit("source must be an existing local file; this helper never downloads")
    record = {
        "schema_version": "independent_source_manifest_v1",
        "source_id": args.source_id,
        "path_recorded_only": str(source),
        "size_bytes": source.stat().st_size,
        "sha256": hash_file(source),
        "copied": False,
        "downloaded": False,
        "license": None,
        "consent_or_lawful_basis": None,
        "privacy_review": None,
        "approval_status": "pending_manual_approval",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "pending_manual_approval", "source_id": args.source_id, "size_bytes": source.stat().st_size, "sha256": record["sha256"]}, indent=2))


if __name__ == "__main__":
    main()

