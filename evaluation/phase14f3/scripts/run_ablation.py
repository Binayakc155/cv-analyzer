from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from evaluation.phase14f3.src.metrics import classification_metrics, ranking_metrics, threshold_from_validation


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--matrix", type=Path, default=ROOT / "evaluation/phase14f3/cache/screening_feature_matrix_v1.npz")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/screening_ablation_v2.json")
    parser.add_argument("--clean", type=Path, default=ROOT / "evaluation/phase14d2/data/screening_relevance_v2_clean_candidate_split_v1.jsonl")
    args = parser.parse_args()
    rows = read(args.clean)
    data = np.load(args.matrix)
    manifest = json.loads(args.matrix.with_suffix(".manifest.json").read_text(encoding="utf-8"))
    names = manifest["feature_names"]
    section = data["splits"].astype(str)[: len(rows)]
    train_mask, val_mask, test_mask = section == "clean_train", section == "clean_validation", section == "clean_test"
    labels = data["labels"][: len(rows)].astype(int)
    groups = {"lexical_only": ["lexical_similarity"], "semantic_only": ["frozen_sbert_similarity", "finetuned_sbert_similarity"], "structured_only": [name for name in names if name not in {"lexical_similarity", "frozen_sbert_similarity", "finetuned_sbert_similarity"}], "lexical_semantic": ["lexical_similarity", "frozen_sbert_similarity", "finetuned_sbert_similarity"], "full_hybrid": list(names), "full_without_missing_evidence": [name for name in names if name != "missing_evidence_rate"]}
    results = {}
    for group_name, selected in groups.items():
        indexes = [names.index(name) for name in selected]
        started = time.perf_counter()
        model = HistGradientBoostingClassifier(max_iter=100, learning_rate=0.08, max_leaf_nodes=15, random_state=42)
        model.fit(data["features"][: len(rows)][train_mask][:, indexes], labels[train_mask])
        validation_scores = model.predict_proba(data["features"][: len(rows)][val_mask][:, indexes])[:, 1]
        test_scores = model.predict_proba(data["features"][: len(rows)][test_mask][:, indexes])[:, 1]
        threshold = threshold_from_validation(labels[val_mask], validation_scores)
        results[group_name] = {"feature_names": selected, "feature_count": len(selected), "training_seconds": round(time.perf_counter() - started, 4), "validation_records": int(val_mask.sum()), "test_records": int(test_mask.sum()), "classification": classification_metrics(labels[test_mask], test_scores, threshold), "ranking": ranking_metrics([str(row["job_group_id"]) for row in rows if row.get("split") == "test"], labels[test_mask], test_scores), "target_derived_features": []}
    report = {"schema_version": "screening_ablation_v2", "scope": "clean_synthetic_grouped_test", "feature_matrix": str(args.matrix.relative_to(ROOT)).replace("\\", "/"), "models": results, "synthetic_only": True, "evaluation_eligible": False, "limitations": ["Ablation values are synthetic development diagnostics; they do not establish generalization.", "Feature availability and missing evidence are measured, not imputed as positive evidence."]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
