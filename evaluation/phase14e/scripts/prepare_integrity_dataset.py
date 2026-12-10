from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


def rows(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def normalized(text: str) -> str:
    return " ".join(text.lower().split())


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in records), encoding="utf-8")


def prepare(source: Path, out: Path) -> dict:
    records = rows(source)
    exact: dict[str, list[dict]] = defaultdict(list)
    for row in records:
        exact[normalized(row.get("text", ""))].append(row)
    duplicate_keys = {key for key, group in exact.items() if len(group) > 1}
    group_splits: dict[str, set[str]] = defaultdict(set)
    template_splits: dict[str, set[str]] = defaultdict(set)
    for row in records:
        group_splits[row.get("document_group_id", row["record_id"])].add(row.get("split", "unknown"))
        template_splits[row.get("template_family", "unknown")].add(row.get("split", "unknown"))
    cross_group = {key for key, values in group_splits.items() if len(values) > 1}
    cross_template = {key for key, values in template_splits.items() if len(values) > 1}
    clean = []
    quarantined = []
    for row in records:
        reasons = []
        key = normalized(row.get("text", ""))
        if key in duplicate_keys:
            reasons.append("exact_duplicate_text")
        if row.get("document_group_id", row["record_id"]) in cross_group:
            reasons.append("document_group_cross_split")
        if row.get("template_family", "unknown") in cross_template:
            reasons.append("template_family_cross_split")
        if reasons:
            quarantined.append({"record_id": row["record_id"], "reasons": reasons, "source_split": row.get("split")})
        else:
            clean.append(row)
    clean_path = out / "cv_integrity_clean_research_v1.jsonl"
    quarantine_path = out / "cv_integrity_quarantine_v1.jsonl"
    write_jsonl(clean_path, clean)
    write_jsonl(quarantine_path, quarantined)
    return {"source": str(source), "source_sha256": digest(source), "source_records": len(records), "clean_records": len(clean), "quarantined_records": len(quarantined), "quarantine_reason_counts": dict(Counter(reason for row in quarantined for reason in row["reasons"])), "exact_duplicate_groups": len(duplicate_keys), "cross_document_groups": len(cross_group), "cross_template_families": len(cross_template), "clean_path": str(clean_path), "quarantine_path": str(quarantine_path), "clean_sha256": digest(clean_path), "quarantine_sha256": digest(quarantine_path), "evaluation_eligible": False, "label_provenance": "synthetic_development_only"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    report = prepare(args.source, args.output)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
