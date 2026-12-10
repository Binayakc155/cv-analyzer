from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "evaluation/phase14c4/screening/screening_relevance_v2.jsonl"
HARD = ROOT / "evaluation/phase14c4/screening/screening_hard_negatives_v2.jsonl"


def read(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8")
    return {"path": str(path.relative_to(ROOT)).replace("\\", "/"), "records": len(rows), "bytes": path.stat().st_size, "sha256": digest(path)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=ROOT / "evaluation/phase14d2/data")
    args = parser.parse_args()
    rows = read(SOURCE)
    buckets = defaultdict(list)
    for row in rows:
        key = " ".join(row["resume_text"].lower().split())[:120]
        buckets[key].append(row)
    cross = {key: value for key, value in buckets.items() if len({row["split"] for row in value}) > 1}
    quarantine_ids = {row["record_id"] for values in cross.values() for row in values}
    quarantined = []
    clean = []
    for row in rows:
        copy = dict(row)
        if row["record_id"] in quarantine_ids:
            copy["near_duplicate_status"] = "cross_split_prefix_bucket_quarantine"
            copy["near_duplicate_bucket_key_length"] = 120
            quarantined.append(copy)
        else:
            copy["near_duplicate_status"] = "not_in_cross_split_prefix_bucket"
            clean.append(copy)
    hard_rows = []
    for row in read(HARD):
        copy = dict(row)
        copy["hard_negative"] = {
            "is_hard_negative": True,
            "source_record_id": row["record_id"],
            "construction_method": "phase14c4.prepare_development_datasets.make_screening_datasets",
            "reason": row.get("label_reason", "same_group_hard_negative"),
            "reason_detail": None,
            "overlap_type": None,
            "label_status": row.get("label_status", "synthetic_public_label"),
            "metadata_recovery": "supported_by_original_generation_script",
        }
        hard_rows.append(copy)
    files = {
        "repaired_hard_negatives": write(args.output_dir / "screening_hard_negatives_v3_repaired.jsonl", hard_rows),
        "cross_split_quarantine": write(args.output_dir / "screening_near_duplicate_cross_split_quarantine_v1.jsonl", quarantined),
        "clean_candidate_split": write(args.output_dir / "screening_relevance_v2_clean_candidate_split_v1.jsonl", clean),
    }
    manifest = {
        "schema_version": "phase14d2_screening_remediation_manifest_v1",
        "original_source": {"path": str(SOURCE.relative_to(ROOT)).replace("\\", "/"), "sha256": digest(SOURCE), "records": len(rows)},
        "original_hard_negative_source": {"path": str(HARD.relative_to(ROOT)).replace("\\", "/"), "sha256": digest(HARD), "records": len(read(HARD))},
        "prefix_heuristic": {"normalization": "lowercase whitespace collapse; first 120 characters", "bucket_count": len(buckets), "cross_split_bucket_count": len(cross), "cross_split_record_count": len(quarantine_ids)},
        "files": files,
        "hard_negative_metadata": {"recovered_fields": ["source_record_id", "construction_method", "reason", "label_status"], "unrecovered_fields": ["reason_detail", "overlap_type"], "unrecovered_policy": "null; not fabricated"},
        "independent_evaluation_ready": False,
        "original_files_modified": False,
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "screening_remediation_manifest_v1.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
