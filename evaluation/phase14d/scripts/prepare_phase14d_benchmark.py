from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "evaluation/phase14c4/screening/screening_relevance_v2.jsonl"


def digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=ROOT / "evaluation/phase14d/data/benchmark_manifest_v1.json")
    args = parser.parse_args()
    source = args.source.resolve()
    records = rows(source)
    # Prefix buckets are intentionally only a diagnostic shortcut detector. They
    # are not proof of semantic duplication and are not removed automatically.
    buckets: defaultdict[str, list[str]] = defaultdict(list)
    for row in records:
        normalized = " ".join(str(row.get("resume_text", "")).lower().split())
        buckets[normalized[:120]].append(str(row["record_id"]))
    duplicate_buckets = {key: values for key, values in buckets.items() if len(values) > 1}
    split_groups = defaultdict(set)
    job_groups = defaultdict(set)
    exact_pairs = set()
    for row in records:
        split_groups[row["candidate_group_id"]].add(row["split"])
        job_groups[row["job_group_id"]].add(row["split"])
        exact_pairs.add((row["candidate_group_id"], row["job_group_id"]))
    manifest = {
        "schema_version": "phase14d_benchmark_manifest_v1",
        "scope": "screening_only",
        "source": {
            "path": str(source.relative_to(ROOT)).replace("\\", "/"),
            "sha256": digest(source),
            "bytes": source.stat().st_size,
            "label_status": "synthetic_public_label",
            "evaluation_eligible": False,
            "license_and_provenance": "MIT synthetic reference recorded in Phase 14C-4 manifest",
        },
        "records": len(records),
        "split_counts": dict(Counter(row["split"] for row in records)),
        "label_counts": dict(Counter(str(row["label"]) for row in records)),
        "candidate_group_split_leakage": sum(len(value) > 1 for value in split_groups.values()),
        "job_group_split_leakage": sum(len(value) > 1 for value in job_groups.values()),
        "exact_pair_duplicates": len(records) - len(exact_pairs),
        "near_duplicate_prefix_bucket_count": len(duplicate_buckets),
        "near_duplicate_prefix_record_count": sum(len(value) for value in duplicate_buckets.values()),
        "near_duplicate_policy": "retained_for_diagnostic_review; not used as independent evaluation evidence",
        "grouping_policy": "candidate_group_id and job_group_id are used for split and ranking grouping",
        "independent_evaluation_ready": False,
        "provenance_blockers": ["historical annotation and independent human-labelled test evidence remain unresolved"],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
