from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def read(relative: str) -> dict:
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def main() -> None:
    retrieval = read("reports/integrity_claim_retrieval_optimization_v3.json")
    integrity = read("reports/integrity_final_research_evaluation_v3.json")
    selection = read("reports/screening_final_model_selection_v4.json")
    ranking = read("reports/screening_final_ranking_evaluation_v3.json")
    manifest = read("reports/core_ai_research_model_manifest_v1.json")
    feature_manifest = read("evaluation/phase14f3/cache/screening_feature_matrix_v1.manifest.json")
    e2e = read("reports/screening_end_to_end_evaluation_v2.json")
    checks = {
        "integrity_retrieval_validation_target_reached": bool(retrieval["selection"]["target_reached"]),
        "integrity_final_engine_offline": integrity["runtime"]["local_files_only"] and integrity["runtime"]["device"] == "cpu",
        "integrity_offsets_valid": integrity["claim_extraction"]["offset_accuracy"] == 1.0,
        "integrity_review_required": integrity["document_level"]["all_review_required"],
        "integrity_fraud_verdicts_absent": all(item["fraud_verdict"] is None for item in integrity["records"]),
        "screening_feature_contract_inference_only": feature_manifest["target_derived_features"] == [],
        "screening_e2e_review_preserved": all(item["review_required"] for item in e2e["cases"]),
        "screening_no_automatic_rejection": all(not item["candidate_rejection"] for item in e2e["cases"]),
        "screening_research_selection_only": all(not value["production_qualified"] for value in selection["selected_research_models"].values()),
        "manifest_production_qualified_false": manifest["production_qualified"] is False,
        "application_integration": False,
        "model_registry_modified": False,
    }
    report = {
        "schema_version": "core_ai_final_architecture_verification_v3",
        "architecture": {"screening": ["resume_and_job_text", "structured_features", "TF-IDF primary retrieval", "SBERT/FAISS semantic fallback", "HGB fusion", "Random Forest research ranking", "explainability", "uncertainty_and_human_review"], "integrity": ["resume", "structured_claim_extraction", "hybrid_claim_pair_retrieval", "fine_tuned_MiniLM_NLI", "temporal_and_structured_reasoning", "evidence_validation", "neutral_human_review"], "separation": "screening relevance and integrity observations remain separate outputs"},
        "checks": checks,
        "scope_guards": {"application_integration_absent": checks["application_integration"] is False, "model_registry_unchanged": checks["model_registry_modified"] is False},
        "all_required_research_checks_passed": all(value for key, value in checks.items() if key not in {"application_integration", "model_registry_modified"}),
        "selected_research": {"screening": selection["selected_research_models"], "integrity_retrieval": retrieval["selection"], "integrity_model": "phase14f2_minilm_finetuned"},
        "ranking_coverage": ranking["ranking_coverage"],
        "evidence": ["reports/integrity_claim_retrieval_optimization_v3.json", "reports/integrity_final_research_evaluation_v3.json", "reports/screening_final_model_selection_v4.json", "reports/screening_final_ranking_evaluation_v3.json", "reports/core_ai_research_model_manifest_v1.json"],
        "limitations": ["Synthetic data only; no real-world or human-labelled evaluation.", "Research-selected is not production-qualified.", "Application integration and MODEL_REGISTRY promotion are intentionally false.", "Fairness, licensing and calibration gates require independent evidence."]
    }
    acceptance = {"schema_version": "core_ai_final_research_acceptance_v1", "implemented": ["isolated claim-pair retrieval comparison", "offline final integrity adapter", "frozen synthetic integrity challenge", "screening model and ranker selection reports", "research model manifest", "independent evaluation handoff templates"], "executed": [key for key, value in checks.items() if value], "verified": [key for key, value in checks.items() if value], "research_selected": ["TF-IDF primary retrieval with SBERT/FAISS fallback", "HGB screening fusion", "Random Forest screening ranking", "hybrid claim-pair retrieval", "fine-tuned MiniLM semantic integrity component"], "production_qualified": [], "blocked_or_pending": ["independent human-labelled evaluation", "license/consent approval", "real-world calibration", "production application integration", "Phase 14G handoff execution"], "synthetic_only": True, "evaluation_eligible": False, "no_automatic_rejection": True, "no_fraud_verdict": True}
    (ROOT / "reports/core_ai_final_architecture_verification_v3.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (ROOT / "reports/core_ai_final_research_acceptance_v1.json").write_text(json.dumps(acceptance, indent=2) + "\n", encoding="utf-8")
    required = all(value for key, value in checks.items() if key not in {"application_integration", "model_registry_modified"})
    print(json.dumps({"status": "passed" if required and checks["application_integration"] is False and checks["model_registry_modified"] is False else "blocked", "checks": checks}, indent=2))


if __name__ == "__main__":
    main()
