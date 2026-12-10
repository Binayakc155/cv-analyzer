from __future__ import annotations

import hashlib
import importlib.metadata
import json
import platform
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def checksum(path: Path) -> str:
    digest = hashlib.sha256()
    if path.is_file():
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest()
    for child in sorted(item for item in path.rglob("*") if item.is_file()):
        digest.update(str(child.relative_to(path)).replace("\\", "/").encode())
        with child.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
    return digest.hexdigest()


def entry(identifier: str, architecture: str, path: str | None, contract: dict, status: str, limitations: list[str]) -> dict:
    resolved = ROOT / path if path else None
    return {"model_identifier": identifier, "architecture": architecture, "checkpoint_path": path, "checkpoint_sha256": checksum(resolved) if resolved and resolved.exists() else None, "checkpoint_present": "not_applicable" if path is None else bool(resolved and resolved.exists()), "dataset_version": "synthetic_phase14f3_or_phase14f2", "training_configuration": {"status": "historical_or_phase14f3_research_checkpoint", "original_artifact_immutable": True}, "input_output_contract": contract, "research_selection_status": status, "production_qualified": False, "licensing": "Local provenance is recorded; upstream license approval remains required before external or production use.", "cpu_inference": True, "dependencies": ["torch", "transformers", "sentence-transformers", "scikit-learn", "joblib"], "known_limitations": limitations}


def main() -> None:
    selection = json.loads((ROOT / "reports/screening_final_model_selection_v4.json").read_text(encoding="utf-8"))
    integrity = json.loads((ROOT / "reports/integrity_final_research_evaluation_v3.json").read_text(encoding="utf-8"))
    models = [
        entry("screening_retrieval_tfidf_v1", "TF-IDF cosine lexical retrieval", None, {"input": "resume_text,job_text", "output": "relevance score; candidates outside Top-K retained"}, "research_selected_primary", ["Synthetic grouped benchmark only.", "SBERT/FAISS remains a semantic fallback; no production retrieval selection."]),
        entry("matching_sbert_v1_frozen", "Sentence-BERT", "models/matching_sbert_v1/frozen_encoder", {"input": "resume_text,job_text", "output": "384-dimensional normalized embeddings and cosine similarity"}, "research_retained_fallback", ["Synthetic development evidence.", "Semantic scores are not hiring probabilities."]),
        entry("screening_fusion_hgb_phase14f3", "Histogram Gradient Boosting feature fusion", "evaluation/phase14f3/checkpoints/histogram_gradient_boosting_v1.joblib", {"input": "17 inference-time screening features", "output": "experimental relevance score with evidence review"}, "research_selected_fusion", ["Feature matrix is synthetic and evaluation-ineligible.", "Unseen challenge exposes shortcut and negative-case failures."]),
        entry("screening_ranking_random_forest_phase14f3", "Random Forest grouped relevance ranker", "evaluation/phase14f3/checkpoints/random_forest_v1.joblib", {"input": "17 inference-time screening features and job groups", "output": "experimental ranking score; rank positions remain review-scoped"}, "research_selected_ranker", ["Selected on validation NDCG only.", "No automatic rejection or hiring probability."]),
        entry("integrity_nli_phase14f2_minilm_finetuned", "Fine-tuned MiniLM sequence classifier", "evaluation/phase14f2/checkpoints/minilm_cv_nli/best", {"input": "claim premise and claim hypothesis", "output": "entailment, contradiction or neutral scores"}, "research_selected_integrity_semantic_component", ["Perfect synthetic results are shortcut evidence.", "Document-level frozen challenge strict recall is limited.", "Output is a review signal, never a fraud verdict."]),
    ]
    report = {"schema_version": "core_ai_research_model_manifest_v1", "generated_for": "Phase 14F-4 isolated research only", "environment": {"python": platform.python_version(), "platform": platform.platform(), "packages": {name: importlib.metadata.version(name) for name in ("torch", "transformers", "sentence-transformers", "scikit-learn", "joblib")}}, "models": models, "selection_report": "reports/screening_final_model_selection_v4.json", "integrity_evaluation_report": "reports/integrity_final_research_evaluation_v3.json", "selected_screening": selection["selected_research_models"], "integrity_runtime": integrity["runtime"], "original_artifacts_modified": False, "application_registry_modified": False, "production_qualified": False, "warnings": ["All datasets remain synthetic and evaluation-ineligible.", "Upstream license and independent human annotation approval remain open.", "Do not copy this manifest into MODEL_REGISTRY.json or application runtime."]}
    output = ROOT / "reports/core_ai_research_model_manifest_v1.json"
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "models": len(models), "missing_checkpoints": [item["model_identifier"] for item in models if item["checkpoint_path"] and not item["checkpoint_present"]]}, indent=2))


if __name__ == "__main__":
    main()
