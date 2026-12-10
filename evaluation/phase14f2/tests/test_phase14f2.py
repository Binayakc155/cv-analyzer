from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
REPORTS = ROOT / "reports"
DATA = ROOT / "evaluation" / "phase14f2" / "data" / "datasets"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_corrected_dataset_validation_passed() -> None:
    report = read_json(REPORTS / "integrity_training_data_validation_v2.json")
    assert report["status"] == "passed"
    assert report["development_exact_duplicate_groups"] == 0
    assert report["development_family_cross_split"] == 0
    assert report["challenge_development_id_overlap"] == 0
    assert report["evaluation_eligible"] is False


def test_required_datasets_and_hashes_are_present() -> None:
    for name in (
        "cv_claim_pair_nli_v2_augmented.jsonl",
        "cv_claim_pair_challenge_v1.jsonl",
        "integrity_training_data_v2.manifest.json",
    ):
        assert (DATA / name).is_file()
    manifest = read_json(DATA / "integrity_training_data_v2.manifest.json")
    assert manifest["synthetic_only"] is True
    assert manifest["evaluation_eligible"] is False
    assert len(manifest["augmented_sha256"]) == 64
    assert len(manifest["final_challenge_sha256"]) == 64
    assert manifest["base_test_preserved"] is True


def test_training_report_is_corrected_cpu_run() -> None:
    report = read_json(ROOT / "evaluation" / "phase14f2" / "checkpoints" / "minilm_cv_nli" / "training_report.json")
    assert report["status"] == "completed"
    assert report["epochs_completed"] == 1
    assert report["resource_observation"]["cpu_only"] is True
    assert report["synthetic_only"] is True
    assert report["evaluation_eligible"] is False
    assert report["test_split_used_for_selection"] is False


def test_baseline_report_contains_requested_cpu_components() -> None:
    report = read_json(REPORTS / "phase14f2_baseline_components_v1.json")
    assert report["schema_version"] == "phase14f2_baseline_components_v1"
    assert {
        "tfidf_logistic_regression",
        "tfidf_linear_svm",
        "structured_random_forest",
        "structured_histogram_gradient_boosting",
        "frozen_sbert_embedding_logistic",
    } <= set(report["models"])
    assert report["models"]["frozen_sbert_embedding_logistic"]["embedding_dimension"] == 384


def test_hybrid_evidence_preserves_review_boundaries() -> None:
    report = read_json(REPORTS / "integrity_end_to_end_evaluation_v2.json")
    checks = report["functional_checks"]
    assert checks["all_offsets_valid"] is True
    assert checks["all_review_required"] is True
    assert checks["all_fraud_verdicts_null"] is True
    assert checks["all_have_claims"] is True


def test_ablation_report_is_explicitly_research_only() -> None:
    report = read_json(REPORTS / "integrity_ablation_v2.json")
    assert report["schema_version"] == "integrity_ablation_v2"
    assert report["synthetic_only"] is True
    assert report["evaluation_eligible"] is False
    assert report["anomaly_ablation"]["definitive_decision_use"] is False


def test_required_phase_reports_are_valid_json() -> None:
    names = (
        "nli_finetuning_experiments_v1.json",
        "nli_advanced_model_comparison_v1.json",
        "integrity_hybrid_optimization_v3.json",
        "integrity_calibration_v2.json",
        "integrity_robustness_v3.json",
        "integrity_ablation_v2.json",
        "integrity_end_to_end_evaluation_v2.json",
    )
    for name in names:
        report = read_json(REPORTS / name)
        assert report["synthetic_only"] is True
        assert report["evaluation_eligible"] is False
