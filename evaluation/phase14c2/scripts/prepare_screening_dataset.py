"""Dependency-free preparation checks for the Phase 14C-2A screening pilot."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable


CORE_FIELDS = {
    "schema_version", "track", "record_id", "candidate_group_id",
    "document_group_id", "job_group_id", "split", "source_type",
    "label_status", "human_label", "evaluation_eligible", "provenance_ref",
    "review_required",
}
TRACKS = {"relevance", "skill_possession", "requirements", "ranking"}
SPLITS = {"development", "train", "validation", "test", "external", "illustrative"}
SOURCE_TYPES = {"fictional", "consented", "licensed_public", "derived"}
LABEL_STATUSES = {"synthetic_development", "human_single", "human_adjudicated", "frozen", "unlabeled"}
SKILL_STATUSES = {"applied", "experienced", "familiar", "aspirational", "negated", "unspecified"}
PRIORITIES = {"mandatory", "preferred", "optional", "not_required", "unspecified"}
EVIDENCE_STATUSES = {"supported", "not_supported", "ambiguous", "contradictory", "not_available"}
RANKING_STATES = {"experimental_ranked", "evidence_review", "not_reranked", "withdrawn"}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_number}: record must be an object")
            value["_source_line"] = line_number
            records.append(value)
    return records


def normalize_text(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def text_fingerprint(record: dict[str, Any]) -> str:
    fields = [record.get("resume_text"), record.get("job_description"), record.get("text"), record.get("evidence_text")]
    payload = "\x1f".join(normalize_text(v) for v in fields if isinstance(v, str))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def token_set(record: dict[str, Any]) -> set[str]:
    text = " ".join(str(record.get(k, "")) for k in ("resume_text", "job_description", "text", "evidence_text"))
    return set(re.findall(r"[a-z0-9][a-z0-9+#.-]*", normalize_text(text)))


def validate_record(record: dict[str, Any], source: str) -> list[str]:
    errors = [f"{source}: missing {field}" for field in sorted(CORE_FIELDS - record.keys())]
    if record.get("schema_version") != "screening_dataset_v2":
        errors.append(f"{source}: invalid schema_version")
    if record.get("track") not in TRACKS:
        errors.append(f"{source}: invalid track")
    if record.get("split") not in SPLITS:
        errors.append(f"{source}: invalid split")
    if record.get("source_type") not in SOURCE_TYPES:
        errors.append(f"{source}: invalid source_type")
    if record.get("label_status") not in LABEL_STATUSES:
        errors.append(f"{source}: invalid label_status")
    if record.get("label_status") == "synthetic_development":
        if record.get("human_label") is not False or record.get("evaluation_eligible") is not False:
            errors.append(f"{source}: synthetic development records cannot be human/evaluation labels")
    if not isinstance(record.get("review_required"), bool):
        errors.append(f"{source}: review_required must be boolean")
    track = record.get("track")
    if track == "skill_possession":
        for field in ("text", "skill_id", "mention", "start", "end", "status", "evidence_quality"):
            if field not in record:
                errors.append(f"{source}: skill record missing {field}")
        if record.get("status") not in SKILL_STATUSES:
            errors.append(f"{source}: invalid skill status")
        if isinstance(record.get("text"), str) and isinstance(record.get("start"), int) and isinstance(record.get("end"), int):
            if not (0 <= record["start"] < record["end"] <= len(record["text"])) or record["text"][record["start"]:record["end"]] != record.get("mention"):
                errors.append(f"{source}: skill evidence offsets do not match mention")
    elif track == "requirements":
        for field in ("requirement_id", "skill_id", "evidence_text", "priority"):
            if field not in record:
                errors.append(f"{source}: requirement record missing {field}")
        if record.get("priority") not in PRIORITIES:
            errors.append(f"{source}: invalid requirement priority")
    elif track == "relevance":
        for field in ("resume_text", "job_description", "requirements", "experience_evidence", "education_evidence", "certification_evidence", "project_evidence", "relevance_grade", "ranking_position", "ranking_state"):
            if field not in record:
                errors.append(f"{source}: relevance record missing {field}")
        grade = record.get("relevance_grade")
        if grade is not None and (isinstance(grade, bool) or not isinstance(grade, int) or grade not in range(5)):
            errors.append(f"{source}: relevance_grade must be null or 0-4")
        if record.get("ranking_position") is not None and (not isinstance(record["ranking_position"], int) or record["ranking_position"] < 1):
            errors.append(f"{source}: ranking_position must be null or positive integer")
        if record.get("ranking_state") not in RANKING_STATES:
            errors.append(f"{source}: invalid ranking_state")
    elif track == "ranking":
        for field in ("candidate_id", "text", "job_description", "relevance_grade", "ranking_position", "ranking_state"):
            if field not in record:
                errors.append(f"{source}: ranking record missing {field}")
        if not isinstance(record.get("candidate_id"), str) or not record.get("candidate_id"):
            errors.append(f"{source}: candidate_id must be non-empty")
        if not isinstance(record.get("text"), str) or not record.get("text").strip():
            errors.append(f"{source}: ranking text must be non-empty")
        grade = record.get("relevance_grade")
        if grade is not None and (isinstance(grade, bool) or not isinstance(grade, int) or grade not in range(5)):
            errors.append(f"{source}: ranking relevance_grade must be null or 0-4")
        if record.get("ranking_position") is not None and (not isinstance(record["ranking_position"], int) or record["ranking_position"] < 1):
            errors.append(f"{source}: ranking_position must be null or positive integer")
        if record.get("ranking_state") not in RANKING_STATES:
            errors.append(f"{source}: invalid ranking_state")
    hard_negative = record.get("hard_negative")
    if isinstance(hard_negative, dict) and hard_negative.get("is_hard_negative"):
        for field in ("source_record_id", "construction_method", "reason", "overlap_type", "label_status"):
            if not hard_negative.get(field):
                errors.append(f"{source}: hard_negative missing {field}")
        if hard_negative.get("label_status") == "human_adjudicated" and record.get("human_label") is not True:
            errors.append(f"{source}: adjudicated hard negative must declare human_label")
    return errors


def analyze(records: Iterable[dict[str, Any]], source_name: str) -> dict[str, Any]:
    records = list(records)
    errors: list[str] = []
    ids: set[str] = set()
    fingerprints: defaultdict[str, list[str]] = defaultdict(list)
    groups: defaultdict[str, set[str]] = defaultdict(set)
    tokens: list[tuple[str, set[str]]] = []
    distributions: Counter[str] = Counter()
    hard_negative_count = 0
    for index, record in enumerate(records, 1):
        source = f"{source_name}:{record.get('_source_line', index)}"
        errors.extend(validate_record(record, source))
        record_id = record.get("record_id")
        if record_id in ids:
            errors.append(f"{source}: duplicate record_id {record_id}")
        ids.add(record_id)
        fingerprints[text_fingerprint(record)].append(str(record_id))
        groups[str(record.get("candidate_group_id"))].add(str(record.get("split")))
        tokens.append((str(record_id), token_set(record)))
        distributions[f"label_status:{record.get('label_status')}"] += 1
        distributions[f"track:{record.get('track')}"] += 1
        if isinstance(record.get("hard_negative"), dict) and record["hard_negative"].get("is_hard_negative"):
            hard_negative_count += 1
    exact_duplicates = {key: value for key, value in fingerprints.items() if len(value) > 1}
    near_duplicates: list[dict[str, Any]] = []
    for index, (left_id, left_tokens) in enumerate(tokens):
        for right_id, right_tokens in tokens[index + 1:]:
            union = left_tokens | right_tokens
            similarity = len(left_tokens & right_tokens) / len(union) if union else 1.0
            if similarity >= 0.85 and left_id != right_id:
                near_duplicates.append({"left": left_id, "right": right_id, "jaccard": round(similarity, 4)})
    leakage_groups = {key: sorted(value) for key, value in groups.items() if len(value) > 1 and "development" not in value}
    if exact_duplicates:
        errors.append(f"{source_name}: exact duplicate fingerprints found")
    if leakage_groups:
        errors.append(f"{source_name}: group appears in multiple non-development splits")
    return {
        "source": source_name,
        "records": len(records),
        "unique_record_ids": len(ids),
        "exact_duplicate_groups": exact_duplicates,
        "near_duplicate_pairs": near_duplicates,
        "group_split_conflicts": leakage_groups,
        "hard_negative_records": hard_negative_count,
        "class_distribution": dict(sorted(distributions.items())),
        "valid": not errors,
        "errors": errors,
    }


def prepare(root: Path) -> dict[str, Any]:
    pilot = root / "pilot"
    files = sorted(pilot.glob("*_pilot_v1.jsonl"))
    reports = [analyze(load_jsonl(path), str(path.relative_to(root))) for path in files]
    all_records = []
    for path in files:
        all_records.extend(load_jsonl(path))
    combined = analyze(all_records, "pilot/all_tracks")
    return {"schema_version": "screening_preparation_report_v1", "root": str(root), "files": reports, "combined": combined, "valid": all(x["valid"] for x in reports) and combined["valid"]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result = prepare(args.root.resolve())
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        result = {"valid": False, "root": str(args.root.resolve()), "errors": [str(exc)]}
    print(json.dumps(result, indent=2))
    return 0 if result.get("valid") else 1


if __name__ == "__main__":
    raise SystemExit(main())
