from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from evaluation.phase14f4.src.claim_retrieval import ClaimPairRetriever, retrieval_metrics


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=ROOT / "evaluation/phase14f1/data/datasets/cv_claim_pair_nli_v1.jsonl")
    parser.add_argument("--semantic-model", type=Path, default=ROOT / "models/matching_sbert_v1/frozen_encoder")
    parser.add_argument("--selection-records", type=int, default=400, help="Common bounded validation/test records used for semantic model selection.")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/integrity_claim_retrieval_optimization_v3.json")
    args = parser.parse_args()
    rows = load(args.dataset)
    validation = [row for row in rows if row.get("split") == "validation"]
    test = [row for row in rows if row.get("split") == "test"]
    methods = ["existing", "structured", "lexical", "sbert", "hybrid", "cross_section"]
    selection_validation = validation[: args.selection_records]
    selection_test = test[: args.selection_records]
    results = {}
    semantic_retriever = ClaimPairRetriever(args.semantic_model)
    plain_retriever = ClaimPairRetriever(None)
    for method in methods:
        retriever = semantic_retriever if method in {"sbert", "hybrid", "cross_section"} else plain_retriever
        results[method] = {"validation": retrieval_metrics(selection_validation, retriever, method), "test": retrieval_metrics(selection_test, retriever, method), "selection_scope": "bounded_common_subset", "status": "passed"}
    semantic_retriever.release()
    plain_retriever.release()
    preference = {"hybrid": 3, "structured": 2, "existing": 1, "sbert": 1, "lexical": 1, "cross_section": 1}
    selected_method = max(results, key=lambda name: (results[name]["validation"]["recall_at_5"], results[name]["validation"]["precision_at_5"], -results[name]["validation"]["candidate_pairs_mean"], preference[name]))
    report = {
        "schema_version": "integrity_claim_retrieval_optimization_v3",
        "dataset": {"path": str(args.dataset.relative_to(ROOT)).replace("\\", "/"), "records": len(rows), "validation_records": len(validation), "test_records": len(test), "selection_validation_records": len(selection_validation), "selection_test_records": len(selection_test), "sha256": hashlib.sha256(args.dataset.read_bytes()).hexdigest(), "synthetic_only": True, "evaluation_eligible": False},
        "methods": results,
        "selection": {"method": selected_method, "selection_split": "validation", "selection_metric": "recall_at_5 then precision_at_5 then fewer candidates", "target_recall_at_5": 0.85, "target_reached": results[selected_method]["validation"]["recall_at_5"] >= 0.85},
        "semantic_model": str(args.semantic_model.relative_to(ROOT)).replace("\\", "/"),
        "limitations": ["Source claims are synthetic reference fields, not human annotations.", "Pair precision treats two matched source claim spans as a relevant pair; this is a diagnostic proxy, not a complete claim graph label.", "No test split was used for method selection.", "Scores and findings remain human-review signals, never fraud verdicts."],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "selected_method": selected_method, "validation": results[selected_method]["validation"], "test": results[selected_method]["test"]}, indent=2))


if __name__ == "__main__":
    main()
