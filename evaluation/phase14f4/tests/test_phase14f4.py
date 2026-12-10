"""Focused validation for the isolated Phase 14F-4 research workspace."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
REPORTS = ROOT / "reports"
WORKSPACE = ROOT / "evaluation" / "phase14f4"


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    assert isinstance(value, dict)
    return value


def test_frozen_challenge_is_unique_and_synthetic() -> None:
    path = WORKSPACE / "data" / "frozen_integrity_challenge_v1.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 16
    assert len({row["record_id"] for row in rows}) == 16
    assert {row["relation"] for row in rows} <= {"contradicts", "consistent", "unknown"}
    assert all("text" in row and row["text"] for row in rows)


def test_retrieval_selection_is_validation_only_and_reports_failure_to_generalize() -> None:
    report = load_json(REPORTS / "integrity_claim_retrieval_optimization_v3.json")
    assert report["selection"]["method"] == "hybrid"
    assert report["selection"]["selection_split"] == "validation"
    assert report["selection"]["target_reached"] is True
    assert report["methods"]["hybrid"]["validation"]["recall_at_5"] >= 0.85
    assert report["methods"]["hybrid"]["test"]["recall_at_5"] < 0.85
    assert report["dataset"]["synthetic_only"] is True
    assert report["dataset"]["evaluation_eligible"] is False


def test_integrity_evaluation_preserves_evidence_and_review_safeguards() -> None:
    report = load_json(REPORTS / "integrity_final_research_evaluation_v3.json")
    assert report["challenge"]["records"] == 16
    assert report["claim_extraction"]["offset_accuracy"] == 1.0
    assert report["document_level"]["strict_false_positive_rate"] == 0.0
    assert report["document_level"]["all_review_required"] is True
    assert all(row["review_required"] is True for row in report["records"])
    assert all(row["fraud_verdict"] is None for row in report["records"])
    assert report["runtime"]["local_files_only"] is True


def test_screening_selection_and_ranking_are_research_only() -> None:
    selection = load_json(REPORTS / "screening_final_model_selection_v4.json")
    ranking = load_json(REPORTS / "screening_final_ranking_evaluation_v3.json")
    selected = selection["selected_research_models"]
    assert selected["retrieval"]["model"] == "tfidf_cosine"
    assert selected["fusion"]["model"] == "histogram_gradient_boosting"
    assert selected["ranking"]["model"] == "random_forest"
    assert all(component["production_qualified"] is False for component in selected.values())
    assert ranking["selected_model"] == "random_forest"
    assert ranking["ranking_coverage"]["automatic_rejection_count"] == 0
    assert ranking["ranking_coverage"]["evidence_review_count"] == 10
    assert ranking["synthetic_only"] is True


def test_architecture_scope_guards_pass() -> None:
    report = load_json(REPORTS / "core_ai_final_architecture_verification_v3.json")
    assert report["all_required_research_checks_passed"] is True
    assert report["checks"]["application_integration"] is False
    assert report["checks"]["model_registry_modified"] is False
    assert report["scope_guards"]["application_integration_absent"] is True
    assert report["scope_guards"]["model_registry_unchanged"] is True


def test_research_manifest_has_verified_checkpoint_hashes() -> None:
    manifest = load_json(REPORTS / "core_ai_research_model_manifest_v1.json")
    assert manifest["production_qualified"] is False
    assert manifest["original_artifacts_modified"] is False
    assert manifest["application_registry_modified"] is False
    assert len(manifest["models"]) == 5
    for model in manifest["models"]:
        if model["checkpoint_present"] is True:
            assert model["checkpoint_sha256"]


def test_handoff_templates_are_valid_versioned_json() -> None:
    expected = {
        "screening_annotation_template.json",
        "integrity_annotation_template.json",
        "ranking_annotation_template.json",
        "evidence_span_annotation_template.json",
    }
    paths = {path.name for path in (WORKSPACE / "handoff").glob("*.json")}
    assert expected <= paths
    for name in expected:
        value = load_json(WORKSPACE / "handoff" / name)
        assert value["schema_version"]
