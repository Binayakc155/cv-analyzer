"""Validate preserved SNLI labels and transfer-only eligibility."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    errors = []
    rows = []
    for line_number, line in enumerate(args.input.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        rows.append(row)
        if row.get("label") not in {"entailment", "contradiction", "neutral"}:
            errors.append(f"line {line_number}: invalid label")
        if row.get("label_status") != "original_public_label" or row.get("human_label") is not True:
            errors.append(f"line {line_number}: original label provenance not preserved")
        if row.get("evaluation_eligible") is not False:
            errors.append(f"line {line_number}: transfer data cannot be evaluation eligible")
        if not row.get("premise") or not row.get("hypothesis"):
            errors.append(f"line {line_number}: missing text")
    counts = Counter(row.get("label") for row in rows)
    result = {
        "records": len(rows),
        "label_counts": dict(sorted(counts.items())),
        "evaluation_eligible": sum(row.get("evaluation_eligible") is True for row in rows),
        "errors": errors,
        "status": "passed" if not errors else "failed",
    }
    print(json.dumps(result, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
