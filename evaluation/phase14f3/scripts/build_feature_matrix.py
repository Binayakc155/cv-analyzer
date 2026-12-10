from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from evaluation.phase14f3.src.features import EmbeddingLookup, ScreeningFeatureBuilder


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--clean", type=Path, default=ROOT / "evaluation/phase14d2/data/screening_relevance_v2_clean_candidate_split_v1.jsonl")
    parser.add_argument("--challenge", type=Path, default=ROOT / "evaluation/phase14f3/data/screening_final_challenge_v1.jsonl")
    parser.add_argument("--fairness", type=Path, default=ROOT / "evaluation/phase14f3/data/screening_fairness_counterfactual_v1.jsonl")
    parser.add_argument("--e2e", type=Path, default=ROOT / "evaluation/phase14f3/data/screening_end_to_end_fictional_v1.jsonl")
    parser.add_argument("--cache-report", type=Path, default=ROOT / "reports/screening_phase14f3_embedding_cache_v1.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not args.output.is_absolute():
        args.output = ROOT / args.output
    clean, challenge, fairness, e2e = read(args.clean), read(args.challenge), read(args.fairness), read(args.e2e)
    cache_report = json.loads(args.cache_report.read_text(encoding="utf-8"))
    def lookup(name: str) -> EmbeddingLookup:
        model = cache_report["models"][name]
        return EmbeddingLookup.load(ROOT / model["index_path"], ROOT / model["cache_path"])
    builder = ScreeningFeatureBuilder([row for row in clean if row.get("split") == "train"], lookup("frozen_sbert"), lookup("finetuned_sbert"))
    all_rows = clean + challenge + fairness + e2e
    matrix, names, raw_values = builder.build(all_rows)
    splits = [str(row.get("split") or "challenge" if row in challenge else row.get("split") or "fixture") for row in all_rows]
    # Preserve explicit sections, independent of any source split field.
    splits = ["clean_" + str(row.get("split")) for row in clean] + ["challenge"] * len(challenge) + ["fairness"] * len(fairness) + ["e2e"] * len(e2e)
    np.savez_compressed(args.output, features=matrix, labels=np.asarray([row.get("label", -1) for row in all_rows], dtype="int8"), record_ids=np.asarray([row.get("record_id") for row in all_rows]), splits=np.asarray(splits))
    manifest = {
        "schema_version": "screening_phase14f3_feature_matrix_v1",
        "output": str(args.output.relative_to(ROOT)).replace("\\", "/"),
        "records": len(all_rows),
        "feature_names": names,
        "sections": {"clean": len(clean), "challenge": len(challenge), "fairness": len(fairness), "e2e": len(e2e)},
        "available_feature_rates": {name: float(sum(values.get(name) is not None for values in raw_values) / len(raw_values)) for name in names},
        "target_derived_features": [],
        "synthetic_only": True,
        "evaluation_eligible": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
