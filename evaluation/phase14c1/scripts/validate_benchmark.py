"""Dependency-free validation for the Phase 14C-1 benchmark foundation."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


SCREENING_REQUIRED = {
    "schema_version", "record_id", "candidate_group_id", "document_group_id",
    "job_group_id", "split", "annotation_status", "source_record_ref",
    "requirements", "experience_evidence", "education_evidence",
    "certification_evidence", "project_evidence", "relevance_grade",
    "ranking_position", "review_required",
}
CONSISTENCY_REQUIRED = {
    "schema_version", "record_id", "candidate_group_id", "document_group_id",
    "split", "annotation_status", "claim_a", "claim_b", "relation_label",
    "reason_code", "evidence_sufficiency", "review_required",
}
SPLITS = {"train", "development", "test", "external", "illustrative", "unassigned"}
ANNOTATION_STATUSES = {"unannotated", "single_annotator", "adjudicated", "frozen", "illustrative_only"}
RELATION_LABELS = {"entails", "contradicts", "consistent", "unknown", "not_comparable"}
REASON_CODES = {"date_conflict", "duration_conflict", "reversed_dates", "role_conflict", "credential_conflict", "skill_scope_conflict", "technology_timeline", "duplicate_or_stuffing", "document_integrity", "no_conflict", "insufficient_evidence", "other"}


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_number}: record must be an object")
            records.append(value)
    return records


def validate_screening(record: dict[str, Any], source: str) -> list[str]:
    errors = [f"{source}: missing {field}" for field in sorted(SCREENING_REQUIRED - record.keys())]
    if record.get("split") not in SPLITS:
        errors.append(f"{source}: invalid split")
    if record.get("annotation_status") not in ANNOTATION_STATUSES:
        errors.append(f"{source}: invalid annotation_status")
    if record.get("split") == "illustrative" and record.get("annotation_status") != "illustrative_only":
        errors.append(f"{source}: illustrative records must be illustrative_only")
    grade = record.get("relevance_grade")
    if grade is not None and (isinstance(grade, bool) or not isinstance(grade, int) or grade not in range(5)):
        errors.append(f"{source}: relevance_grade must be null or an integer from 0 to 4")
    if not isinstance(record.get("requirements"), list):
        errors.append(f"{source}: requirements must be a list")
    if record.get("ranking_position") is not None and (isinstance(record["ranking_position"], bool) or not isinstance(record["ranking_position"], int) or record["ranking_position"] < 1):
        errors.append(f"{source}: ranking_position must be null or a positive integer")
    if not isinstance(record.get("review_required"), bool):
        errors.append(f"{source}: review_required must be boolean")
    return errors


def validate_consistency(record: dict[str, Any], source: str) -> list[str]:
    errors = [f"{source}: missing {field}" for field in sorted(CONSISTENCY_REQUIRED - record.keys())]
    if record.get("split") not in SPLITS:
        errors.append(f"{source}: invalid split")
    if record.get("annotation_status") not in ANNOTATION_STATUSES:
        errors.append(f"{source}: invalid annotation_status")
    if record.get("split") == "illustrative" and record.get("annotation_status") != "illustrative_only":
        errors.append(f"{source}: illustrative records must be illustrative_only")
    if record.get("relation_label") not in RELATION_LABELS:
        errors.append(f"{source}: invalid relation_label")
    if record.get("reason_code") not in REASON_CODES:
        errors.append(f"{source}: invalid reason_code")
    if not isinstance(record.get("claim_a"), dict) or not isinstance(record.get("claim_b"), dict):
        errors.append(f"{source}: claim_a and claim_b must be objects")
    if not isinstance(record.get("review_required"), bool):
        errors.append(f"{source}: review_required must be boolean")
    return errors


def validate(root: Path) -> dict[str, Any]:
    errors: list[str] = []
    manifest_path = root / "manifests" / "benchmark_manifest_v1.json"
    manifest = read_json(manifest_path)
    if manifest.get("status") != "foundation_templates_only":
        errors.append("manifest: unexpected status")
    if manifest.get("data_present") is not False or manifest.get("human_gold_labels_present") is not False:
        errors.append("manifest: foundation must not claim data or human gold labels")
    screening_path = root / "templates" / "screening_examples_v1.jsonl"
    consistency_path = root / "templates" / "consistency_examples_v1.jsonl"
    screening = read_jsonl(screening_path)
    consistency = read_jsonl(consistency_path)
    for index, record in enumerate(screening, 1):
        errors.extend(validate_screening(record, f"{screening_path}:{index}"))
    for index, record in enumerate(consistency, 1):
        errors.extend(validate_consistency(record, f"{consistency_path}:{index}"))
    return {
        "valid": not errors,
        "root": str(root),
        "screening_template_records": len(screening),
        "consistency_template_records": len(consistency),
        "human_gold_records": 0,
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result = validate(args.root.resolve())
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        result = {"valid": False, "root": str(args.root.resolve()), "errors": [str(exc)]}
    print(json.dumps(result, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
