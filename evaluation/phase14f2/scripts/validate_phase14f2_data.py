from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


def load(path: Path) -> list[dict]: return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--base", type=Path, required=True); parser.add_argument("--augmented", type=Path, required=True); parser.add_argument("--challenge", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args(); base = load(args.base); augmented = load(args.augmented); challenge = load(args.challenge)
    families = defaultdict(set); exact = defaultdict(list); errors = []
    for row in base + augmented:
        families[row["template_family"]].add(row["split"]); exact[" ".join((row["premise"] + " " + row["hypothesis"]).lower().split())].append(row["claim_pair_id"])
        if row.get("human_label") is not False or row.get("evaluation_eligible") is not False: errors.append({"id": row["claim_pair_id"], "error": "provenance_gate"})
    challenge_ids = {row["claim_pair_id"] for row in challenge}; development_ids = {row["claim_pair_id"] for row in base + augmented}; overlap = sorted(challenge_ids & development_ids)
    report = {"schema_version": "integrity_training_data_validation_v2", "base_records": len(base), "augmented_records": len(augmented), "challenge_records": len(challenge), "base_split_counts": dict(Counter(row.get("split") for row in base)), "augmented_split_counts": dict(Counter(row.get("split") for row in augmented)), "challenge_label_counts": dict(Counter(row.get("expected_label") for row in challenge)), "development_family_cross_split": sum(len(splits) > 1 for splits in families.values()), "development_exact_duplicate_groups": sum(len(ids) > 1 for ids in exact.values()), "challenge_development_id_overlap": len(overlap), "challenge_sha256": hashlib.sha256(args.challenge.read_bytes()).hexdigest(), "errors": errors, "status": "passed" if not errors and not overlap and sum(len(splits) > 1 for splits in families.values()) == 0 else "failed", "synthetic_only": True, "evaluation_eligible": False}
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8"); print(json.dumps(report, indent=2)); return 0 if report["status"] == "passed" else 1


if __name__ == "__main__": raise SystemExit(main())
