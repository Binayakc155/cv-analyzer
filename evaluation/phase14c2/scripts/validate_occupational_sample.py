"""Validate an acquired occupational reference sample without dependencies."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


REQUIRED = {
    "schema_version", "record_id", "track", "source_type", "label_status",
    "evaluation_eligible", "occupation_code", "occupation_title",
    "occupation_description", "evidence_offsets", "review_required",
}


def fingerprint(record: dict) -> str:
    text = " ".join(
        " ".join(str(record.get(key, "")).casefold().split())
        for key in ("occupation_code", "occupation_title", "occupation_description")
    )
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    records = []
    errors = []
    for line_number, line in enumerate(args.input.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"line {line_number}: invalid JSON: {exc}")
            continue
        missing = REQUIRED - record.keys()
        if missing:
            errors.append(f"line {line_number}: missing {sorted(missing)}")
        if record.get("evaluation_eligible") is not False:
            errors.append(f"line {line_number}: occupational reference cannot be evaluation eligible")
        if record.get("label_status") != "unlabeled_reference":
            errors.append(f"line {line_number}: unexpected label_status")
        if record.get("source_type") != "licensed_public":
            errors.append(f"line {line_number}: unexpected source_type")
        records.append(record)
    fingerprints = [fingerprint(record) for record in records]
    duplicate_count = len(fingerprints) - len(set(fingerprints))
    result = {
        "records": len(records),
        "errors": errors,
        "exact_duplicate_records": duplicate_count,
        "evaluation_eligible_records": sum(bool(r.get("evaluation_eligible")) for r in records),
        "status": "passed" if not errors and duplicate_count == 0 else "failed",
    }
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
