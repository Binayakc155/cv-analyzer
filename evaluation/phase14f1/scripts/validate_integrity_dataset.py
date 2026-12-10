from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--dataset", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args()
    rows = [json.loads(line) for line in args.dataset.read_text(encoding="utf-8").splitlines() if line.strip()]
    errors = []; groups = defaultdict(set); pairs = defaultdict(set); families = defaultdict(set); exact = defaultdict(list); offsets = 0
    for row in rows:
        groups[row["document_group_id"]].add(row["split"]); pairs[row["claim_pair_group_id"]].add(row["split"]); families[row["template_family"]].add(row["split"]); exact[" ".join(row["text"].lower().split())].append(row["record_id"])
        for claim in row["claims"]:
            if row["text"][claim["start"]:claim["end"]] != claim["text"]: errors.append({"record_id": row["record_id"], "error": "offset_mismatch", "claim_id": claim["claim_id"]})
            else: offsets += 1
        if row.get("human_label") is not False or row.get("evaluation_eligible") is not False: errors.append({"record_id": row["record_id"], "error": "provenance_gate"})
    cross = lambda values: sum(1 for items in values.values() if len(items) > 1)
    report = {"schema_version": "integrity_dataset_validation_v3", "records": len(rows), "sha256": hashlib.sha256(args.dataset.read_bytes()).hexdigest(), "split_counts": dict(Counter(row["split"] for row in rows)), "relation_counts": dict(Counter(row["relation"] for row in rows)), "category_counts": dict(Counter(row["category"] for row in rows)), "template_families": len(families), "template_family_cross_split": cross(families), "document_group_cross_split": cross(groups), "claim_pair_group_cross_split": cross(pairs), "exact_duplicate_groups": sum(1 for values in exact.values() if len(values) > 1), "evidence_offsets_checked": offsets, "errors": errors, "status": "passed" if not errors and cross(families) == 0 and cross(groups) == 0 and cross(pairs) == 0 else "failed"}
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8"); print(json.dumps(report, indent=2)); return 0 if report["status"] == "passed" else 1


if __name__ == "__main__": raise SystemExit(main())
