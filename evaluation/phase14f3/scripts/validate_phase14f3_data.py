from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def normalized(row: dict) -> str:
    return re.sub(r"\s+", " ", (row.get("resume_text", "") + " || " + row.get("job_text", "")).lower()).strip()


def group_leakage(rows: list[dict], field: str) -> int:
    groups: defaultdict[str, set[str]] = defaultdict(set)
    for row in rows:
        groups[str(row.get(field))].add(str(row.get("split")))
    return sum(len(values) > 1 for values in groups.values())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--clean", type=Path, default=ROOT / "evaluation/phase14d2/data/screening_relevance_v2_clean_candidate_split_v1.jsonl")
    parser.add_argument("--augmentation", type=Path, default=ROOT / "evaluation/phase14f3/data/screening_hard_negative_augmentation_v1.jsonl")
    parser.add_argument("--challenge", type=Path, default=ROOT / "evaluation/phase14f3/data/screening_final_challenge_v1.jsonl")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    clean, augmentation, challenge = read(args.clean), read(args.augmentation), read(args.challenge)
    errors: list[str] = []
    if group_leakage(clean, "candidate_group_id") or group_leakage(clean, "job_group_id"):
        errors.append("clean candidate/job group crosses splits")
    if len({normalized(row) for row in clean}) != len(clean):
        errors.append("clean exact duplicate pair exists")
    source_pairs = {normalized(row) for row in clean}
    challenge_overlap = sum(normalized(row) in source_pairs for row in challenge)
    if challenge_overlap:
        errors.append("challenge pair overlaps clean reference")
    if len({normalized(row) for row in challenge}) != len(challenge):
        errors.append("challenge exact duplicate pair exists")
    for row in augmentation:
        if row.get("split") != "train" or row.get("augmentation", {}).get("source_split") != "train":
            errors.append("augmentation is not train-only")
            break
    template_families = sorted({row.get("template_family") for row in challenge})
    if len(template_families) < 4:
        errors.append("final challenge does not contain four template families")
    if any(row.get("human_label") for row in clean + augmentation + challenge):
        errors.append("unexpected human label marker")
    report = {
        "schema_version": "screening_phase14f3_data_validation_v1",
        "clean_records": len(clean),
        "clean_split_counts": dict(Counter(row.get("split") for row in clean)),
        "clean_candidate_group_cross_split": group_leakage(clean, "candidate_group_id"),
        "clean_job_group_cross_split": group_leakage(clean, "job_group_id"),
        "clean_exact_duplicate_count": len(clean) - len({normalized(row) for row in clean}),
        "augmentation_records": len(augmentation),
        "augmentation_split_counts": dict(Counter(row.get("split") for row in augmentation)),
        "challenge_records": len(challenge),
        "challenge_label_counts": dict(Counter(row.get("label") for row in challenge)),
        "challenge_template_families": template_families,
        "challenge_clean_overlap": challenge_overlap,
        "challenge_exact_duplicate_count": len(challenge) - len({normalized(row) for row in challenge}),
        "errors": errors,
        "status": "passed" if not errors else "failed",
        "synthetic_only": True,
        "evaluation_eligible": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
