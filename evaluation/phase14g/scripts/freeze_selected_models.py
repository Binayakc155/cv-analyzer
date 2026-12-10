"""Create a read-only independent-evaluation manifest from Phase 14F-4 evidence."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_path(path: Path) -> str | None:
    if not path.exists():
        return None
    digest = hashlib.sha256()
    if path.is_file():
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest()
    for child in sorted(item for item in path.rglob("*") if item.is_file()):
        digest.update(str(child.relative_to(path)).replace("\\", "/").encode("utf-8"))
        with child.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "evaluation/phase14g/manifests/frozen_model_manifest_v1.json")
    args = parser.parse_args()

    selection = read_json(ROOT / "reports/screening_final_model_selection_v4.json")
    retrieval = read_json(ROOT / "reports/integrity_claim_retrieval_optimization_v3.json")
    integrity = read_json(ROOT / "reports/integrity_final_research_evaluation_v3.json")
    manifest = read_json(ROOT / "reports/core_ai_research_model_manifest_v1.json")

    selected = manifest["models"]
    frozen_models = []
    for item in selected:
        path_text = item.get("checkpoint_path")
        resolved = ROOT / path_text if path_text else None
        frozen_models.append({
            "model_identifier": item["model_identifier"],
            "architecture": item["architecture"],
            "checkpoint_path": path_text,
            "checkpoint_sha256": sha256_path(resolved) if resolved else None,
            "checkpoint_present": item.get("checkpoint_present"),
            "dataset_version": item.get("dataset_version"),
            "input_output_contract": item.get("input_output_contract"),
            "dependencies": item.get("dependencies", []),
            "original_artifact_immutable": True,
            "application_registry_modified": False,
        })

    hgb = selection["selected_research_models"]["fusion"]
    ranking = selection["selected_research_models"]["ranking"]
    feature_names = next(
        (value.get("feature_names") for value in selection["comparisons"]["fusion"].values() if value.get("feature_names")),
        [],
    )
    report = {
        "schema_version": "independent_frozen_model_manifest_v1",
        "status": "frozen_for_independent_evaluation",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "freeze_policy": "read-only; no checkpoint, MODEL_REGISTRY.json or application modification permitted",
        "models": frozen_models,
        "selected_screening": {
            "retrieval": selection["selected_research_models"]["retrieval"],
            "fusion": {**hgb, "threshold_from_validation": hgb["validation"].get("threshold")},
            "ranking": {**ranking, "threshold_from_validation": selection["comparisons"]["ranking"]["random_forest"]["classification"]["validation"].get("threshold") if selection["comparisons"]["ranking"]["random_forest"].get("classification") else None},
        },
        "selected_integrity": {
            "retrieval": {
                "method": retrieval["selection"]["method"],
                "selection_split": retrieval["selection"]["selection_split"],
                "candidate_limit": 10,
                "target_recall_at_5": retrieval["selection"]["target_recall_at_5"],
            },
            "semantic_model": integrity["pipeline"][4],
            "review_required": True,
            "fraud_verdict": None,
        },
        "feature_contract": {
            "screening_features": feature_names,
            "target_derived_features": [],
            "inference_time_only": True,
            "null_values_preserved": True,
        },
        "calibration": {
            "status": "synthetic_validation_only",
            "independent_calibration_performed": False,
            "metrics": None,
            "thresholds_must_not_be_tuned_on_frozen_test": True,
        },
        "dataset_and_protocol": {
            "development_dataset": "synthetic_phase14f2_phase14f3",
            "development_evaluation_eligible": False,
            "independent_benchmark": "not_available",
            "human_labels": False,
            "protocol": "evaluation/phase14g/data/schemas plus independent annotation guide",
        },
        "software": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "packages": {name: importlib.metadata.version(name) for name in ("torch", "transformers", "sentence-transformers", "scikit-learn", "joblib")},
        },
        "source_reports": [
            "reports/core_ai_research_model_manifest_v1.json",
            "reports/screening_final_model_selection_v4.json",
            "reports/integrity_claim_retrieval_optimization_v3.json",
            "reports/integrity_final_research_evaluation_v3.json",
        ],
        "promotion": {"production_qualified": False, "application_integration": False, "MODEL_REGISTRY_modified": False},
        "limitations": [
            "All available model-selection evidence is synthetic and evaluation-ineligible.",
            "No human-labelled independent benchmark is currently frozen.",
            "Integrity retrieval generalization remains unresolved.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    missing = [item["model_identifier"] for item in frozen_models if item["checkpoint_path"] and not item["checkpoint_present"]]
    print(json.dumps({"status": "passed" if not missing else "blocked", "models": len(frozen_models), "missing_checkpoints": missing, "output": str(args.output.relative_to(ROOT))}, indent=2))


if __name__ == "__main__":
    main()

