"""Validate an independent benchmark without creating labels or modifying data."""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value.casefold()).strip()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--track", choices=["screening", "ranking", "integrity"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = read_jsonl(args.input)
    errors: list[str] = []
    duplicate_ids: set[str] = set()
    normalized_texts: dict[str, str] = {}
    candidate_splits: defaultdict[str, set[str]] = defaultdict(set)
    job_splits: defaultdict[str, set[str]] = defaultdict(set)
    offsets_checked = 0
    for index, row in enumerate(rows):
        record_id = row.get("record_id") or row.get("ranking_group_id")
        if not record_id:
            errors.append(f"row[{index}] missing record_id")
            continue
        if record_id in duplicate_ids:
            errors.append(f"duplicate record id: {record_id}")
        duplicate_ids.add(record_id)
        if row.get("label_source") not in {"human_independent", "human_adjudicated"}:
            errors.append(f"row[{index}] is not a human-labelled record")
        if row.get("evaluation_eligible") is not True:
            errors.append(f"row[{index}] is not marked evaluation_eligible=true")
        if row.get("candidate_group_id") and row.get("split"):
            candidate_splits[row["candidate_group_id"]].add(row["split"])
        if row.get("job_group_id") and row.get("split"):
            job_splits[row["job_group_id"]].add(row["split"])
        text = normalize(f"{row.get('resume_text', '')}\n{row.get('job_text', '')}")
        if text:
            normalized_texts[record_id] = text
        for span in row.get("evidence_spans", []):
            start, end = span.get("start"), span.get("end")
            if not isinstance(start, int) or not isinstance(end, int) or start < 0 or start >= end:
                errors.append(f"row[{index}] invalid evidence offsets")
            else:
                offsets_checked += 1
    exact_duplicates = len(normalized_texts) - len(set(normalized_texts.values()))
    near_duplicate_pairs = 0
    ids = list(normalized_texts)
    for left_index, left_id in enumerate(ids):
        for right_id in ids[left_index + 1 :]:
            if SequenceMatcher(None, normalized_texts[left_id], normalized_texts[right_id]).ratio() >= 0.98:
                near_duplicate_pairs += 1
    candidate_leakage = sum(len(splits) > 1 for splits in candidate_splits.values())
    job_leakage = sum(len(splits) > 1 for splits in job_splits.values())
    result = {
        "schema_version": "independent_benchmark_validation_v1",
        "track": args.track,
        "records": len(rows),
        "human_label_records": sum(row.get("label_source") in {"human_independent", "human_adjudicated"} for row in rows),
        "exact_duplicate_count": exact_duplicates,
        "near_duplicate_pair_count": near_duplicate_pairs,
        "candidate_group_split_leakage": candidate_leakage,
        "job_group_split_leakage": job_leakage,
        "evidence_offsets_checked": offsets_checked,
        "errors": errors,
        "status": "passed" if rows and not errors and exact_duplicates == 0 and candidate_leakage == 0 and job_leakage == 0 else "blocked",
        "evaluation_eligible": bool(rows) and not errors and exact_duplicates == 0 and candidate_leakage == 0 and job_leakage == 0,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["status"] == "passed" else 2)


if __name__ == "__main__":
    main()
