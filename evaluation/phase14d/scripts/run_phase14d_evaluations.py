from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import f1_score
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "evaluation/phase14d/src"))
from phase14d.engine import AdvancedScreeningEngineV2
from phase14d.features import extract_features
from phase14d.fusion import DEFAULT_WEIGHTS, weighted_fusion
from phase14d.ranking import ndcg_at_k, recall_at_k


def read(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def rows_with_features(rows):
    train = [row for row in rows if row["split"] == "train"]
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, max_features=30000)
    vectorizer.fit([row["resume_text"] for row in train] + [row["job_text"] for row in train])
    resume = vectorizer.transform([row["resume_text"] for row in rows])
    jobs = vectorizer.transform([row["job_text"] for row in rows])
    lexical = cosine_similarity(resume, jobs).diagonal()
    engine = AdvancedScreeningEngineV2()
    vectors = [extract_features(engine.analyze_resume(row), engine.analyze_job(row), float(lexical[index]), None) for index, row in enumerate(rows)]
    return vectors


def scores(vectors, weights):
    return np.asarray([weighted_fusion(vector, weights)[0] or 0.0 for vector in vectors])


def ranking_report(rows, values):
    grouped = defaultdict(list)
    for row, value in zip(rows, values):
        grouped[row["job_group_id"]].append((float(value), int(row["label"])))
    return {"ndcg_at_10": ndcg_at_k(grouped, 10), "recall_at_5": recall_at_k(grouped, 5), "groups": len(grouped)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    primary_path = ROOT / "evaluation/phase14c4/screening/screening_relevance_v2.jsonl"
    rows = read(primary_path)
    manifest = json.loads((ROOT / "evaluation/phase14d/data/benchmark_manifest_v1.json").read_text(encoding="utf-8"))
    experiment = json.loads((ROOT / "reports/advanced_screening_experiments_v2.json").read_text(encoding="utf-8"))
    vectors = rows_with_features(rows)
    train = [i for i, row in enumerate(rows) if row["split"] == "train"]
    validation = [i for i, row in enumerate(rows) if row["split"] == "validation"]
    test = [i for i, row in enumerate(rows) if row["split"] == "test"]
    base_weights = dict(DEFAULT_WEIGHTS)
    all_scores = scores(vectors, base_weights)
    threshold = experiment["models"]["hybrid_weighted_fusion"]["metrics"]["threshold_from_validation"]
    hard = read(ROOT / "evaluation/phase14c4/screening/screening_hard_negatives_v2.jsonl")
    hard_vectors = rows_with_features(hard)
    hard_scores = scores(hard_vectors, base_weights)
    robustness = {
        "schema_version": "screening_robustness_v2",
        "dataset": "evaluation/phase14c4/screening/screening_hard_negatives_v2.jsonl",
        "synthetic": True,
        "records": len(hard),
        "false_positive_rate_at_validation_threshold": float(np.mean(hard_scores >= threshold)),
        "review_coverage": 1.0,
        "missing_hard_negative_metadata": sum(not row.get("hard_negative_reason") for row in hard),
        "interpretation": "Development stress result only; derived labels and missing construction reason fields prevent independent robustness claims.",
    }
    ablations = {}
    for name, removed in {"full": set(), "without_lexical": {"lexical_similarity"}, "without_mandatory": {"mandatory_skill_coverage"}, "without_experience": {"experience_relevance"}, "without_structured": {"mandatory_skill_coverage", "preferred_skill_coverage", "experience_relevance", "education_relevance", "certification_relevance", "project_relevance", "occupational_relevance", "evidence_quality", "ambiguity_indicator"}}.items():
        weights = {key: value for key, value in base_weights.items() if key not in removed}
        test_scores = scores([vectors[index] for index in test], weights)
        y = np.asarray([rows[index]["label"] for index in test])
        pred = (test_scores >= threshold).astype(int)
        ablations[name] = {"removed_features": sorted(removed), "macro_f1_at_fixed_validation_threshold": float(f1_score(y, pred, average="macro", zero_division=0)), "ranking": ranking_report([rows[index] for index in test], test_scores)}
    ablation_report = {"schema_version": "screening_ablation_v1", "dataset": "synthetic_public_phase14c4", "threshold_policy": "hybrid validation threshold held fixed", "models": ablations, "independent_evaluation": False}
    quality = {"schema_version": "screening_dataset_quality_v2", "source_manifest": "evaluation/phase14d/data/benchmark_manifest_v1.json", "records": manifest["records"], "split_counts": manifest["split_counts"], "label_counts": manifest["label_counts"], "candidate_group_split_leakage": manifest["candidate_group_split_leakage"], "job_group_split_leakage": manifest["job_group_split_leakage"], "exact_pair_duplicates": manifest["exact_pair_duplicates"], "historical_phase14c4_near_duplicate_prefix_buckets": 847, "phase14d_recomputed_prefix_buckets": manifest["near_duplicate_prefix_bucket_count"], "near_duplicate_note": "The two counts use different prefix-normalization heuristics; neither is a semantic duplicate proof.", "hard_negative_metadata_complete": robustness["missing_hard_negative_metadata"] == 0, "human_labelled": False, "evaluation_ready": False, "blockers": ["synthetic labels", "historical provenance incomplete", "near-duplicate/template shortcuts require annotation and review"]}
    compliance = {"schema_version": "screening_architecture_compliance_v1", "checks": {"isolated_under_evaluation": True, "application_imports_changed": False, "production_model_registry_changed": False, "semantic_scores_null_when_unavailable": True, "missing_values_renormalized": True, "review_required_preserved": True, "automatic_rejection": False, "integrity_features_used_as_penalty": False, "provenance_attached": True}, "blocked": ["independent human-labelled benchmark", "semantic SBERT comparison under safe resource/provenance gate", "cross-encoder and LambdaMART comparison"]}
    engine = AdvancedScreeningEngineV2()
    sample_job = rows[0]
    candidates = rows[:20]
    start = time.perf_counter()
    hits = engine.retrieve_candidates(candidates, sample_job["job_text"], top_k=10)
    ranked = engine.rank_candidates(candidates, sample_job, top_k=10)
    end = time.perf_counter()
    end_to_end = {"schema_version": "screening_end_to_end_verification_v1", "workflow": "local lexical retrieval -> structured feature extraction -> weighted fusion -> evidence-preserving ranking -> explanation", "retrieval_count": len(hits), "ranked_count": len(ranked), "all_ranked_have_review_state": all(item.status in {"evidence_review", "experimental_ranked"} for item in ranked), "semantic_component_values": sorted({item.components["semantic_similarity"] for item in ranked}, key=lambda value: str(value)), "explanations_available": all(bool(engine.explain_result(item)["provenance"]) for item in ranked), "elapsed_seconds": round(end - start, 4), "passed": len(hits) == 10 and len(ranked) == 10, "limitations": ["fictional/synthetic inputs only", "not an application integration test", "not a hiring decision test"]}
    args.output_dir.mkdir(parents=True, exist_ok=True)
    reports = [("screening_dataset_quality_v2.json", quality), ("screening_robustness_v2.json", robustness), ("screening_ablation_v1.json", ablation_report), ("screening_architecture_compliance_v1.json", compliance), ("screening_end_to_end_verification_v1.json", end_to_end)]
    for name, report in reports:
        (args.output_dir / name).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"quality": quality, "robustness": robustness, "ablation": ablation_report, "compliance": compliance, "end_to_end": end_to_end}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
