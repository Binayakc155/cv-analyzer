"""Validate Phase 14C-4 provenance, evidence and leakage controls."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def normalized(text: str) -> str:
    return re.sub(r"\W+", " ", text.lower()).strip()


def validate_screening(path: Path) -> dict:
    records = rows(path)
    errors = []
    ids = [row.get("record_id") for row in records]
    if len(ids) != len(set(ids)):
        errors.append("duplicate screening record IDs")
    candidate_splits: dict[str, set[str]] = defaultdict(set)
    job_splits: dict[str, set[str]] = defaultdict(set)
    exact_texts = Counter()
    prefix_buckets = Counter()
    labels = Counter()
    for row in records:
        if row.get("human_label") is not False or row.get("evaluation_eligible") is not False:
            errors.append(f"screening provenance error:{row.get('record_id')}")
        split = row.get("split")
        candidate_splits[row.get("candidate_group_id")].add(split)
        job_splits[row.get("job_group_id")].add(split)
        labels[str(row.get("label"))] += 1
        exact_texts[hashlib.sha256((normalized(row.get("resume_text", "")) + "|" + normalized(row.get("job_text", ""))).encode()).hexdigest()] += 1
        prefix_buckets[normalized(row.get("resume_text", ""))[:100] + "|" + normalized(row.get("job_text", ""))[:100]] += 1
    leaked_candidates = [key for key, values in candidate_splits.items() if len(values) > 1]
    leaked_jobs = [key for key, values in job_splits.items() if len(values) > 1]
    if leaked_candidates or leaked_jobs:
        errors.append(f"group leakage candidates={len(leaked_candidates)} jobs={len(leaked_jobs)}")
    exact_duplicates = sum(value - 1 for value in exact_texts.values() if value > 1)
    near_duplicate_buckets = sum(value - 1 for value in prefix_buckets.values() if value > 1)
    return {"records": len(records), "label_counts": dict(labels), "split_counts": dict(Counter(row.get("split") for row in records)), "candidate_group_leaks": len(leaked_candidates), "job_group_leaks": len(leaked_jobs), "exact_duplicate_records": exact_duplicates, "near_duplicate_bucket_records_for_review": near_duplicate_buckets, "errors": errors}


def validate_integrity(path: Path) -> dict:
    records = rows(path)
    errors = []
    ids = [row.get("record_id") for row in records]
    if len(ids) != len(set(ids)):
        errors.append("duplicate integrity record IDs")
    group_splits: dict[str, set[str]] = defaultdict(set)
    categories = Counter()
    relations = Counter()
    exact_texts = Counter()
    for row in records:
        if row.get("human_label") is not False or row.get("evaluation_eligible") is not False:
            errors.append(f"integrity provenance error:{row.get('record_id')}")
        group_splits[row.get("document_group_id")].add(row.get("split"))
        categories[row.get("category")] += 1
        relations[row.get("relation")] += 1
        exact_texts[normalized(row.get("text", ""))] += 1
        for claim in row.get("claims", []):
            evidence = claim.get("text", "")
            start, end = claim.get("start"), claim.get("end")
            if not isinstance(start, int) or not isinstance(end, int) or row.get("text", "")[start:end] != evidence:
                errors.append(f"invalid evidence:{row.get('record_id')}")
    leaks = [key for key, values in group_splits.items() if len(values) > 1]
    if leaks:
        errors.append(f"integrity document group leakage:{len(leaks)}")
    return {"records": len(records), "relation_counts": dict(relations), "category_counts": dict(categories), "split_counts": dict(Counter(row.get("split") for row in records)), "document_group_leaks": len(leaks), "exact_duplicate_records": sum(value - 1 for value in exact_texts.values() if value > 1), "errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--screening", type=Path, required=True)
    parser.add_argument("--integrity", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = {"screening": validate_screening(args.screening), "integrity": validate_integrity(args.integrity)}
    result["status"] = "passed" if not result["screening"]["errors"] and not result["integrity"]["errors"] else "failed"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
