"""Focused Phase 14G preparation checks; no human or personal data is used."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
WORKSPACE = ROOT / "evaluation" / "phase14g"
REPORTS = ROOT / "reports"


def read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(value, dict)
    return value


def test_frozen_manifest_is_local_and_immutable() -> None:
    manifest = read_json(WORKSPACE / "manifests" / "frozen_model_manifest_v1.json")
    assert manifest["status"] == "frozen_for_independent_evaluation"
    assert len(manifest["models"]) == 5
    assert all(item["original_artifact_immutable"] is True for item in manifest["models"])
    assert all(item["checkpoint_present"] is not False for item in manifest["models"])
    assert manifest["promotion"]["production_qualified"] is False
    assert manifest["promotion"]["application_integration"] is False
    assert manifest["promotion"]["MODEL_REGISTRY_modified"] is False
    assert manifest["feature_contract"]["target_derived_features"] == []


def test_independent_reports_are_explicitly_blocked_with_null_metrics() -> None:
    readiness = read_json(REPORTS / "independent_dataset_readiness_v1.json")
    screening = read_json(REPORTS / "screening_independent_evaluation_v1.json")
    integrity = read_json(REPORTS / "integrity_independent_evaluation_v1.json")
    acceptance = read_json(REPORTS / "core_ai_independent_acceptance_v1.json")
    assert readiness["status"] == "blocked"
    assert readiness["evaluation_eligible_records"] == 0
    assert screening["status"] == "blocked"
    assert integrity["status"] == "blocked"
    assert all(value is None for value in screening["metrics"].values())
    assert all(value is None for value in integrity["metrics"].values())
    assert acceptance["production_qualified"] is False
    assert acceptance["fraud_verdict"] is None


def test_annotation_progress_and_agreement_are_pending_without_human_labels() -> None:
    progress = read_json(REPORTS / "human_annotation_progress_v1.json")
    agreement = read_json(REPORTS / "inter_annotator_agreement_v1.json")
    assert progress["annotation_interface_ready"] is True
    assert progress["records_completed"] == 0
    assert progress["model_predictions_visible_during_initial_annotation"] is False
    assert agreement["status"] == "pending"
    assert agreement["cohen_kappa"] is None
    assert agreement["weighted_kappa"] is None


def test_source_matrix_does_not_approve_resume_like_acquisition() -> None:
    matrix = read_json(WORKSPACE / "templates" / "source_approval_matrix_v1.json")
    assert matrix["acquisition_performed"] is False
    assert all(source["evaluation_eligible"] is False for source in matrix["sources"])
    assert read_json(WORKSPACE / "data" / "schemas" / "screening_annotation_schema_v1.json")["schema_version"]
    assert read_json(WORKSPACE / "data" / "schemas" / "ranking_annotation_schema_v1.json")["schema_version"]
    assert read_json(WORKSPACE / "data" / "schemas" / "integrity_annotation_schema_v1.json")["schema_version"]


def test_annotation_workbench_is_local_and_uses_escaped_text() -> None:
    html = (WORKSPACE / "annotation" / "annotation_workbench.html").read_text(encoding="utf-8")
    assert "http://" not in html and "https://" not in html
    assert "localStorage" in html
    assert "Export JSON" in html and "Export CSV" in html
    assert "pre.textContent" in html
    assert "model predictions are intentionally hidden" in html.lower()


def test_required_handoff_templates_and_protocol_docs_exist() -> None:
    paths = [
        WORKSPACE / "templates" / "consent_anonymization_template.md",
        WORKSPACE / "templates" / "adjudication_record_template.json",
        WORKSPACE / "annotation" / "annotation_workbench.html",
        ROOT / "INDEPENDENT_EVALUATION_PROTOCOL_V1.md",
        ROOT / "HUMAN_ANNOTATION_GUIDE_V2.md",
        ROOT / "INDEPENDENT_BENCHMARK_STATUS_V1.md",
        ROOT / "CORE_AI_INDEPENDENT_EVALUATION_V1.md",
    ]
    assert all(path.exists() for path in paths)
