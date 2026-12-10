"""Validate fictional CV-integrity records and evidence offsets."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


RELATIONS = {"entails", "contradicts", "consistent", "unknown", "not_comparable"}
REQUIRED = {
    "schema_version", "record_id", "document_group_id", "source_type",
    "label_status", "human_label", "evaluation_eligible", "provenance_ref",
    "text", "claims", "relation", "category", "reason_code",
    "verification_status", "review_required",
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    errors = []
    records = []
    categories = Counter()
    relations = Counter()
    for line_number, line in enumerate(args.input.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        record = json.loads(line)
        records.append(record)
        missing = REQUIRED - record.keys()
        if missing:
            errors.append(f"line {line_number}: missing {sorted(missing)}")
        if record.get("schema_version") != "cv_integrity_dataset_v1":
            errors.append(f"line {line_number}: invalid schema")
        if record.get("source_type") != "fictional" or record.get("label_status") != "synthetic_development":
            errors.append(f"line {line_number}: source/label provenance is not synthetic development")
        if record.get("human_label") is not False or record.get("evaluation_eligible") is not False:
            errors.append(f"line {line_number}: synthetic record incorrectly eligible or human-labeled")
        if record.get("relation") not in RELATIONS:
            errors.append(f"line {line_number}: invalid relation")
        text = record.get("text", "")
        for claim in record.get("claims", []):
            evidence = claim.get("evidence", {})
            start, end = evidence.get("start"), evidence.get("end")
            value = evidence.get("text")
            if not isinstance(start, int) or not isinstance(end, int) or text[start:end] != value:
                errors.append(f"line {line_number}: invalid evidence offset")
        categories[record.get("category", "missing")] += 1
        relations[record.get("relation", "missing")] += 1
    required_categories = {
        "employment_duration_contradiction", "reversed_dates", "overlapping_employment_consistent",
        "skill_possession_contradiction", "education_inconsistency", "certification_inconsistency",
        "technology_timeline_contradiction", "duplicate_content_signal", "ambiguous_claim",
        "insufficient_evidence", "unusual_career_history_consistent",
    }
    missing_categories = sorted(required_categories - categories.keys())
    if missing_categories:
        errors.append(f"missing required categories: {missing_categories}")
    result = {
        "records": len(records),
        "categories": dict(sorted(categories.items())),
        "relations": dict(sorted(relations.items())),
        "human_labels": sum(record.get("human_label") is True for record in records),
        "evaluation_eligible": sum(record.get("evaluation_eligible") is True for record in records),
        "errors": errors,
        "status": "passed" if not errors else "failed",
    }
    print(json.dumps(result, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
