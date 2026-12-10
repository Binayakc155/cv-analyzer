from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def load(path): return json.loads(path.read_text(encoding="utf-8"))


def main():
    semantic_path = ROOT / "reports/screening_semantic_comparison_v2.json"
    semantic = load(semantic_path)
    experiment = load(ROOT / "reports/advanced_screening_experiments_v2.json")
    hybrid = load(ROOT / "reports/screening_hybrid_experiments_v3.json")
    semantic["full_benchmark_baseline_references"] = {"tfidf_logistic": experiment["models"]["tfidf_logistic_baseline"], "structured_random_forest": experiment["models"]["structured_random_forest"], "weighted_fusion": experiment["models"]["hybrid_weighted_fusion"], "hybrid_models": hybrid["models"]}
    semantic["neural_ranking_probe_reference"] = "reports/screening_neural_ranking_probe_v1.json"
    semantic_path.write_text(json.dumps(semantic, indent=2) + "\n", encoding="utf-8")

    remediation = load(ROOT / "evaluation/phase14d2/data/screening_remediation_manifest_v1.json")
    robustness = load(ROOT / "reports/screening_robustness_v2.json")
    hard_report = {"schema_version": "screening_hard_negative_remediation_v1", "original_records": remediation["original_hard_negative_source"]["records"], "repaired_records": remediation["files"]["repaired_hard_negatives"]["records"], "recovered_metadata": remediation["hard_negative_metadata"]["recovered_fields"], "unrecovered_metadata": remediation["hard_negative_metadata"]["unrecovered_fields"], "baseline_false_positive_rate": robustness["false_positive_rate_at_validation_threshold"], "replacement_model_evaluation": "not run; metadata repair does not change labels and no test tuning was performed", "quarantine": remediation["files"]["cross_split_quarantine"], "clean_candidate_split": remediation["files"]["clean_candidate_split"], "original_files_modified": False, "independent_evaluation_ready": False, "limitations": ["Generic same_group_hard_negative is the only source-supported reason.", "Fine-grained keyword stuffing, negation, aspiration and transferable-skill labels require new approved annotation.", "All records remain synthetic and evaluation-ineligible."]}
    (ROOT / "reports/screening_hard_negative_remediation_v1.json").write_text(json.dumps(hard_report, indent=2) + "\n", encoding="utf-8")

    structured = load(ROOT / "reports/screening_structured_component_probe_v1.json")
    neural = load(ROOT / "reports/screening_neural_ranking_probe_v1.json")
    completion = {"schema_version": "screening_architecture_completion_v2", "scope": "research_only_screening", "components": {"existing_constrained_bert_ner": {"status": structured["components"]["constrained_bert_ner"]["status"], "evidence": "reports/screening_structured_component_probe_v1.json"}, "contextual_skill_possession": {"status": structured["components"]["contextual_skill_possession"]["status"], "evidence": "reports/screening_structured_component_probe_v1.json"}, "requirement_classification": {"status": structured["components"]["requirement_rule_classification"]["status"], "note": "Rule classifier executed; BERT priority comparison remains outside the bounded probe."}, "experience_interval_reasoning": {"status": "implemented_and_unit_tested", "unknown_values_preserved": True}, "education_matching": {"status": "implemented_and_unit_tested", "unknown_values_preserved": True}, "certification_matching": {"status": "implemented_and_unit_tested", "unknown_values_preserved": True}, "project_relevance": {"status": "implemented_contract_only", "reason": "source benchmark does not provide independent project evidence"}, "transferable_occupational_context": {"status": "implemented_local_reference_adapter", "source": "O*NET 31.0 local reference"}, "sbert_retrieval_faiss": {"status": "passed_representative_sample", "evidence": "reports/screening_semantic_comparison_v2.json"}, "cross_encoder_reranking": {"status": "passed_representative_sample", "evidence": "reports/screening_semantic_comparison_v2.json"}, "hybrid_feature_fusion": {"status": "passed_full_synthetic_benchmark", "evidence": "reports/screening_hybrid_experiments_v3.json"}, "existing_neural_ranking": {"status": neural["status"], "ranked_count": neural.get("ranked_count"), "evidence": "reports/screening_neural_ranking_probe_v1.json"}, "calibration_uncertainty": {"status": "passed_synthetic_diagnostic", "evidence": "reports/screening_calibration_fairness_v1.json"}, "counterfactual_fairness": {"status": "passed_fictional_pair_check_only", "evidence": "reports/screening_calibration_fairness_v1.json"}, "explainability_provenance": {"status": "passed", "evidence": "reports/screening_end_to_end_verification_v1.json"}}, "blocked_or_unverified": ["full-benchmark deep-model metrics", "independent human-labelled benchmark", "pairwise/listwise learning-to-rank comparison", "XGBoost/LightGBM ranking due uninstalled dependencies and no approval", "real-world calibration or fairness certification", "fine-grained hard-negative labels"], "production_integration": False, "automatic_rejection": False, "model_registry_modified": False}
    (ROOT / "reports/screening_architecture_completion_v2.json").write_text(json.dumps(completion, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"semantic": semantic_path.name, "hard_negative": "screening_hard_negative_remediation_v1.json", "architecture": "screening_architecture_completion_v2.json"}, indent=2))


if __name__ == "__main__": main()
