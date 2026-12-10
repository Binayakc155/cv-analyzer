"""Validate that a provenance register is complete before benchmark use."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


REQUIRED = {"source_id", "provider", "source_url", "version", "license", "consent_or_lawful_basis", "allowed_use", "file_hashes", "pii_review", "anonymization_method", "group_keys", "split_manifest_hash", "retention_date", "approval_owner"}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    payload = json.loads(args.path.read_text(encoding="utf-8"))
    errors: list[str] = []
    for index, record in enumerate(payload.get("records", [])):
        missing = sorted(key for key in REQUIRED if not record.get(key))
        if missing:
            errors.append(f"record[{index}] missing: {','.join(missing)}")
    result = {
        "schema_version": "independent_provenance_validation_v1",
        "records": len(payload.get("records", [])),
        "errors": errors,
        "status": "passed" if not errors and payload.get("records") else "pending",
        "approval_gate": "complete provenance and consent are required before evaluation eligibility",
    }
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if not errors else 1)


if __name__ == "__main__":
    main()

