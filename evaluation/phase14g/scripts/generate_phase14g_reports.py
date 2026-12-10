"""Generate explicit pending/blocked Phase 14G reports with null metrics."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from run_independent_evaluation import pending

ROOT = Path(__file__).resolve().parents[3]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    target = {"consented_anonymized_cvs": 20, "job_descriptions": 10, "relevance_pairs": 100, "skill_annotations": 100, "integrity_cases": 50, "ranking_groups": 10, "independent_evaluators": 2}
    readiness = {
        "schema_version": "independent_dataset_readiness_v1",
        "status": "blocked",
        "evaluation_eligible_records": 0,
        "human_labelled_records": 0,
        "targets": target,
        "shortfall": target,
        "sources_investigated": ["O*NET 31.0", "ESCO", "Djinni Recruitment Dataset", "Lang-UK candidate profiles", "project-owned consented benchmark"],
        "acquisition_performed": False,
        "blockers": ["No source has complete project approval, consent/privacy record and independent human labels.", "No frozen independent test set exists.", "Historical local data is synthetic or provenance-incomplete."],
        "synthetic_records_excluded": True,
    }
    progress = {
        "schema_version": "human_annotation_progress_v1",
        "status": "pending",
        "annotation_interface_ready": True,
        "records_presented": 0,
        "records_completed": 0,
        "evaluators_registered": 0,
        "independent_evaluators_required": 2,
        "screening_targets": {"relevance_pairs": 100, "skill_annotations": 100, "ranking_groups": 10},
        "integrity_target": 50,
        "model_predictions_visible_during_initial_annotation": False,
        "reason": "Human annotation has not started because no approved human-labelled source has been supplied.",
    }
    agreement = {"schema_version": "inter_annotator_agreement_v1", "status": "pending", "units_received": 0, "paired_units": 0, "evaluators": [], "raw_agreement": None, "cohen_kappa": None, "weighted_kappa": None, "krippendorff_alpha": None, "reason": "No independent annotations available."}
    acceptance = {
        "schema_version": "core_ai_independent_acceptance_v1",
        "status": "blocked_at_human_annotation_gate",
        "screening": {"classification": "research_prototype", "recommendation": "requires further development and independent evaluation", "metrics": None},
        "integrity": {"classification": "research_prototype", "recommendation": "requires further development; retrieval generalization must be resolved", "metrics": None},
        "production_qualified": False,
        "application_integration": False,
        "automatic_rejection": False,
        "fraud_verdict": None,
        "next_gate": "approved consented anonymized records, two independent evaluators, adjudicated frozen benchmark",
    }
    values = {
        "independent_dataset_readiness_v1.json": readiness,
        "human_annotation_progress_v1.json": progress,
        "inter_annotator_agreement_v1.json": agreement,
        "core_ai_independent_acceptance_v1.json": acceptance,
    }
    for name, value in values.items():
        (args.output_dir / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "blocked", "reports_written": list(values)}, indent=2))


if __name__ == "__main__":
    main()

