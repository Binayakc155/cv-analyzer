from __future__ import annotations

import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[3]


def load_json(relative: str) -> dict:
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def test_data_manifest_is_isolated_and_challenge_has_four_families() -> None:
    manifest = load_json("evaluation/phase14f3/data/screening_phase14f3_data_manifest_v1.json")
    assert manifest["synthetic_only"] is True
    assert manifest["evaluation_eligible"] is False
    validation = load_json("reports/screening_phase14f3_data_validation_v1.json")
    assert validation["clean_candidate_group_cross_split"] == 0
    assert validation["clean_job_group_cross_split"] == 0
    assert len(validation["challenge_template_families"]) == 4
    assert validation["challenge_records"] == 56


def test_feature_matrix_is_inference_only() -> None:
    matrix_path = ROOT / "evaluation/phase14f3/cache/screening_feature_matrix_v1.npz"
    manifest = json.loads(matrix_path.with_suffix(".manifest.json").read_text(encoding="utf-8"))
    matrix = np.load(matrix_path)
    assert matrix["features"].shape[0] == manifest["records"]
    assert len(manifest["feature_names"]) == matrix["features"].shape[1]
    assert manifest["target_derived_features"] == []


def test_required_phase14f3_reports_are_synthetic_and_present() -> None:
    names = (
        "screening_semantic_evaluation_v3.json",
        "screening_retrieval_optimization_v2.json",
        "screening_hybrid_optimization_v4.json",
        "screening_learning_to_rank_v2.json",
        "screening_hard_negative_evaluation_v2.json",
        "screening_calibration_v2.json",
        "screening_fairness_counterfactual_v2.json",
        "screening_ablation_v2.json",
        "screening_end_to_end_evaluation_v2.json",
    )
    for name in names:
        report = load_json(f"reports/{name}")
        scope = report.get("dataset", report.get("data", {}))
        assert report.get("synthetic_only", scope.get("synthetic_only")) is True
        assert report.get("evaluation_eligible", scope.get("evaluation_eligible")) is False


def test_e2e_preserves_human_review_and_no_rejection() -> None:
    report = load_json("reports/screening_end_to_end_evaluation_v2.json")
    assert len(report["cases"]) == 10
    assert all(item["review_required"] is True for item in report["cases"])
    assert all(item["candidate_rejection"] is False for item in report["cases"])


def test_notebooks_are_valid_unexecuted_json() -> None:
    notebook_dir = ROOT / "evaluation/phase14f3/notebooks"
    notebooks = sorted(notebook_dir.glob("*.ipynb"))
    assert len(notebooks) == 3
    for path in notebooks:
        notebook = json.loads(path.read_text(encoding="utf-8"))
        assert notebook["nbformat"] == 4
        assert all(not cell.get("outputs") and cell.get("execution_count") is None for cell in notebook["cells"] if cell["cell_type"] == "code")
