from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import psutil

ROOT = Path(__file__).resolve().parents[3]


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-selection", type=Path, default=ROOT / "reports/screening_final_model_selection_v4.json")
    parser.add_argument("--output-ranking", type=Path, default=ROOT / "reports/screening_final_ranking_evaluation_v3.json")
    args = parser.parse_args()
    retrieval = load(ROOT / "reports/screening_retrieval_optimization_v2.json")
    hybrid = load(ROOT / "reports/screening_hybrid_optimization_v4.json")
    learning = load(ROOT / "reports/screening_learning_to_rank_v2.json")
    semantic = load(ROOT / "reports/screening_semantic_evaluation_v3.json")
    e2e = load(ROOT / "reports/screening_end_to_end_evaluation_v2.json")
    candidates = {name: value for name, value in hybrid["models"].items() if "classification" in value}
    selected_fusion = max(candidates, key=lambda name: (candidates[name]["classification"]["validation"]["macro_f1"], -candidates[name]["classification"]["validation"]["false_positive_rate"]))
    ranking_candidates = {name: value for name, value in learning["models"].items()}
    selected_ranking = max(ranking_candidates, key=lambda name: ranking_candidates[name]["ranking"]["validation"]["ndcg_at_10"])
    selected_retrieval = max(retrieval["models"], key=lambda name: retrieval["models"][name]["validation"]["ndcg_at_10"])
    selection_report = {
        "schema_version": "screening_final_model_selection_v4",
        "selection_policy": "validation-only; historical test metrics are reported but never used to select",
        "selected_research_models": {
            "retrieval": {"model": selected_retrieval, "role": "primary lexical retrieval; SBERT/FAISS retained as semantic fallback", "validation": retrieval["models"][selected_retrieval]["validation"], "research_selected": True, "production_qualified": False},
            "fusion": {"model": selected_fusion, "checkpoint": "evaluation/phase14f3/checkpoints/histogram_gradient_boosting_v1.joblib" if selected_fusion == "histogram_gradient_boosting" else f"evaluation/phase14f3/checkpoints/{selected_fusion}_v1.joblib", "validation": candidates[selected_fusion]["classification"]["validation"], "research_selected": True, "production_qualified": False},
            "ranking": {"model": selected_ranking, "checkpoint": f"evaluation/phase14f3/checkpoints/{selected_ranking}_v1.joblib" if selected_ranking != "ranknet" else "evaluation/phase14f3/checkpoints/ranknet_v1.pt", "validation": ranking_candidates[selected_ranking]["ranking"]["validation"], "research_selected": True, "production_qualified": False},
        },
        "comparisons": {"retrieval": retrieval["models"], "fusion": hybrid["models"], "ranking": learning["models"], "semantic": semantic["models"]},
        "limitations": ["All comparison data is synthetic and evaluation-ineligible.", "BERT cross-encoder results are bounded samples and are not full-benchmark comparisons.", "No model is promoted to application runtime or added to MODEL_REGISTRY.json.", "Experimental scores are relevance diagnostics, not hiring probabilities."],
    }
    args.output_selection.parent.mkdir(parents=True, exist_ok=True)
    args.output_selection.write_text(json.dumps(selection_report, indent=2) + "\n", encoding="utf-8")

    matrix = np.load(ROOT / "evaluation/phase14f3/cache/screening_feature_matrix_v1.npz")
    manifest = load(ROOT / "evaluation/phase14f3/cache/screening_feature_matrix_v1.manifest.json")
    clean_records = 4615
    test_mask = matrix["splits"].astype(str)[:clean_records] == "clean_test"
    test_features = matrix["features"][:clean_records][test_mask]
    checkpoint = ROOT / "evaluation/phase14f3/checkpoints" / ("histogram_gradient_boosting_v1.joblib" if selected_ranking == "histogram_gradient_boosting" else f"{selected_ranking}_v1.joblib")
    process = psutil.Process()
    before = process.memory_info().rss
    model = joblib.load(checkpoint)
    started = time.perf_counter()
    scores = model.predict_proba(test_features)[:, 1]
    elapsed = time.perf_counter() - started
    ranking_report = {
        "schema_version": "screening_final_ranking_evaluation_v3",
        "selection_split": "validation",
        "selected_model": selected_ranking,
        "selected_validation_metrics": ranking_candidates[selected_ranking]["ranking"]["validation"],
        "historical_test_metrics": ranking_candidates[selected_ranking]["ranking"]["test"],
        "common_benchmark_models": {name: value["ranking"] for name, value in learning["models"].items()},
        "ranking_coverage": {"fictional_e2e_cases": len(e2e["cases"]), "ranked_research_order_count": sum(item.get("research_order_position") is not None for item in e2e["cases"]), "evidence_review_count": sum(item["status"] == "evidence_review" for item in e2e["cases"]), "automatic_rejection_count": 0, "outside_top_k_policy": "candidates outside Top-K remain visible and are not rejected"},
        "runtime": {"test_records": int(len(test_features)), "inference_seconds": round(elapsed, 6), "seconds_per_record": round(elapsed / max(len(test_features), 1), 8), "rss_delta_bytes": int(process.memory_info().rss - before), "checkpoint": str(checkpoint.relative_to(ROOT)).replace("\\", "/"), "feature_names": manifest["feature_names"], "cpu_only": True},
        "synthetic_only": True,
        "evaluation_eligible": False,
        "limitations": ["Ranking coverage is measured on fictional research cases only.", "The selected research ranker does not override abstention or human review.", "No rank position is a hiring decision or probability."],
    }
    args.output_ranking.parent.mkdir(parents=True, exist_ok=True)
    args.output_ranking.write_text(json.dumps(ranking_report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "selected_retrieval": selected_retrieval, "selected_fusion": selected_fusion, "selected_ranking": selected_ranking, "ranking_runtime": ranking_report["runtime"]}, indent=2))


if __name__ == "__main__":
    main()
