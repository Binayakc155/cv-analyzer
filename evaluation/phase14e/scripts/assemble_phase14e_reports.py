from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def read(name: str):
    return json.loads((ROOT / "reports" / name).read_text(encoding="utf-8"))


def main() -> int:
    semantic = read("cv_integrity_semantic_experiments_v2.json")
    robustness = read("cv_integrity_robustness_v2.json")
    e2e = read("cv_integrity_end_to_end_verification_v1.json")
    hybrid = {"schema_version": "cv_integrity_hybrid_experiments_v2", "scope": "research-only integrity assessment", "synthetic_only": True, "independent_evaluation": False, "components": ["deterministic temporal rules", "structured claim extraction", "lexical semantic review adapter", "knowledge release-date reference", "document duplicate/keyword signals", "existing anomaly_final_v1 autoencoder"], "comparisons": {"rule_only_or_unified_engine": semantic["model_results"]["unified_research_engine"], "structured_plus_lexical": semantic["model_results"]["structured_random_forest"], "tfidf_ml_baseline": semantic["model_results"]["tfidf_logistic_regression"], "full_hybrid_challenge": robustness["ablation"]["full_engine"]}, "selection_decision": "Retain the unified engine as a review-oriented research pipeline because it preserves evidence and abstention; do not promote any score as a fraud probability or production decision.", "limitations": ["Synthetic template and lexical shortcuts remain.", "No human-labelled CV integrity evaluation set.", "No pretrained NLI checkpoint was available locally.", "Anomaly model is an experimental supporting signal only."]}
    ablation = {"schema_version": "cv_integrity_ablation_v1", "source": "reports/cv_integrity_robustness_v2.json", "synthetic_only": True, "results": robustness["ablation"], "interpretation": "On the bounded fictional challenge, temporal rules contribute the clearest observed signal; semantic/document layers are incomplete and require human-labelled claim pairs before architectural promotion.", "no_test_tuning": True}
    compliance = {"schema_version": "cv_integrity_architecture_compliance_v1", "architecture": ["document parsing boundary", "information/claim extraction", "claim normalization", "claim-pair generation", "temporal reasoning", "semantic review adapter", "cross-section reasoning", "knowledge reference", "anomaly/document signals", "hybrid aggregation", "evidence validation", "uncertainty/abstention", "explainable output"], "implemented": ["claim offsets and normalized claim contracts", "bounded claim pairs", "temporal reversed/duration/overlap rules", "technology release reference layer", "cross-section skill/qualification/evidence rules", "document duplicate and keyword signals", "existing autoencoder research adapter", "unified AdvancedCVIntegrityEngineV2", "fictional end-to-end verification"], "partial_or_blocked": ["pretrained NLI: blocked by missing local checkpoint/acquired corpus", "document authenticity: not implemented; metadata alone is insufficient", "external claim verification: intentionally not performed", "human evaluation/fairness/calibration: blocked by missing approved labels", "production API integration: prohibited in Phase 14E"], "application_files_changed": False, "model_registry_changed": False, "original_artifacts_changed": False, "automatic_rejection": False, "fraud_verdict": False}
    for name, payload in [("cv_integrity_hybrid_experiments_v2.json", hybrid), ("cv_integrity_ablation_v1.json", ablation), ("cv_integrity_architecture_compliance_v1.json", compliance)]:
        (ROOT / "reports" / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"created": [name for name, _ in [("cv_integrity_hybrid_experiments_v2.json", hybrid), ("cv_integrity_ablation_v1.json", ablation), ("cv_integrity_architecture_compliance_v1.json", compliance)]]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
