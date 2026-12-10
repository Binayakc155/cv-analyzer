from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def hypothesis(row: dict) -> str:
    category = row["category"]
    if category == "reversed_dates":
        return "The employment period is ordered chronologically from the earlier year to the later year."
    if category == "duration_contradiction":
        return "The detailed employment dates and the stated duration agree exactly."
    if category == "conflicting_experience":
        return "The candidate did not work for the organization named in the experience history."
    if category == "skill_contradiction":
        return "The candidate has no professional experience using the named skill."
    if category == "education_conflict":
        return "The qualification claims in the document have no conflicting level or completion year."
    if category == "certification_conflict":
        return "The certification dates are mutually consistent."
    if category == "project_conflict":
        return "The project timeline has a completion date after its start date."
    if category in {"overlap_consistent", "freelance_consistent", "unusual_consistent"}:
        return "The document explains that the overlapping secondary activity was limited or part-time."
    if category == "education_consistent":
        return "The education section and profile report the same qualification."
    if category == "skill_aspiration":
        return "The named skill is verified professional experience rather than an aspiration."
    if category == "technology_timeline_unknown":
        return "The technology release timeline is definitively verified by the resume alone."
    if category == "numerical_conflict":
        return "The reported numerical outcomes have the same scope and attribution."
    if category == "ambiguous_claim":
        return "The resume clearly establishes the candidate's individual responsibility."
    return "The claim has complete supporting evidence that can be independently verified from this resume."


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.input.read_text(encoding="utf-8").splitlines() if line.strip()]
    output = []
    for row in rows:
        label = {"contradicts": "contradiction", "consistent": "entailment", "unknown": "neutral"}[row["relation"]]
        record = {
            "schema_version": "cv_claim_pair_nli_v1",
            "claim_pair_id": f"nli:{row['record_id']}",
            "record_id": row["record_id"],
            "document_group_id": row["document_group_id"],
            "template_family": row["template_family"],
            "split": row["split"],
            "category": row["category"],
            "premise": row["text"],
            "hypothesis": hypothesis(row),
            "label": label,
            "label_explanation": row["reason_code"],
            "label_provenance": "synthetic_development_only",
            "human_label": False,
            "evaluation_eligible": False,
            "review_required": True,
            "source_claims": row["claims"],
        }
        record["pair_sha256"] = hashlib.sha256((record["premise"] + "\n" + record["hypothesis"]).encode()).hexdigest()
        output.append(record)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in output), encoding="utf-8")
    families: dict[str, set[str]] = {}
    for row in output:
        families.setdefault(row["template_family"], set()).add(row["split"])
    manifest = {
        "schema_version": "cv_claim_pair_nli_v1",
        "records": len(output),
        "split_counts": {split: sum(row["split"] == split for row in output) for split in ("train", "validation", "test")},
        "label_counts": {label: sum(row["label"] == label for row in output) for label in ("entailment", "contradiction", "neutral")},
        "template_family_cross_split": sum(len(splits) > 1 for splits in families.values()),
        "sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
        "synthetic_only": True,
        "evaluation_eligible": False,
    }
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
