"""Recheck the acquired public synthetic matching tables against their manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    errors = []
    filenames = [table["filename"] for table in manifest.get("tables", [])]
    if len(filenames) != len(set(filenames)):
        errors.append("duplicate manifest filenames")
    total = 0
    for table in manifest.get("tables", []):
        path = args.manifest.parent / table["filename"]
        if not path.is_file():
            errors.append(f"missing:{path}")
            continue
        size = path.stat().st_size
        total += size
        if size != table["bytes"]:
            errors.append(f"size:{table['filename']}")
        if digest(path) != table["sha256"]:
            errors.append(f"sha256:{table['filename']}")
    if total != manifest.get("total_bytes"):
        errors.append("total_bytes")
    result = {"status": "passed" if not errors else "failed", "files_checked": len(filenames), "total_bytes": total, "errors": errors}
    print(json.dumps(result, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
