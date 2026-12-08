"""Inspect serialized scikit-learn artifacts without modifying or re-exporting them."""

from __future__ import annotations

import json
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn


ROOT = Path(__file__).resolve().parents[1]


def estimator_metadata(value):
    metadata = {"type": type(value).__name__}
    if hasattr(value, "n_features_in_"):
        metadata["n_features_in"] = int(value.n_features_in_)
    if hasattr(value, "n_outputs_"):
        metadata["n_outputs"] = int(value.n_outputs_)
    if hasattr(value, "named_steps"):
        metadata["pipeline_steps"] = list(value.named_steps)
        metadata["steps"] = {name: estimator_metadata(step) for name, step in value.named_steps.items()}
    return metadata


def load_with_warnings(path: Path):
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        value = joblib.load(path)
    return value, sorted({str(item.message) for item in captured})


def main() -> int:
    config = json.loads((ROOT / "models/ranking_v1/config.json").read_text(encoding="utf-8"))
    feature_order = config["features"]
    targets = {
        "ranking_pipeline": ROOT / "models/ranking_v1/neural_pointwise.joblib",
        "ranking_calibrator": ROOT / "models/ranking_final_v1/neural_pointwise_calibrator.joblib",
        "anomaly_autoencoder_config": ROOT / "models/anomaly_final_v1/autoencoder_config.joblib",
    }
    results = []
    for name, path in targets.items():
        value, captured = load_with_warnings(path)
        item = {"name": name, "path": path.relative_to(ROOT).as_posix(), "serialized_version": "1.6.1", "runtime_version": sklearn.__version__, "warnings": captured, "artifact_type": type(value).__name__}
        if name == "ranking_pipeline":
            metadata = estimator_metadata(value)
            frame = pd.DataFrame([[0.25] * len(feature_order)], columns=feature_order)
            first = np.asarray(value.predict(frame), dtype=float)
            second = np.asarray(value.predict(frame), dtype=float)
            item.update({"feature_order": feature_order, "metadata": metadata, "input_dimensions": list(frame.shape), "output_dimensions": list(first.shape), "finite_output": bool(np.isfinite(first).all()), "deterministic": bool(np.allclose(first, second))})
        elif name == "ranking_calibrator":
            metadata = estimator_metadata(value)
            first = np.asarray(value.predict([[0.25]]), dtype=float)
            second = np.asarray(value.predict([[0.25]]), dtype=float)
            item.update({"metadata": metadata, "input_dimensions": [1, 1], "output_dimensions": list(first.shape), "finite_output": bool(np.isfinite(first).all()), "deterministic": bool(np.allclose(first, second))})
        else:
            item.update({"metadata": {"keys": sorted(value) if isinstance(value, dict) else []}, "input_dimensions": None, "output_dimensions": None, "finite_output": None, "deterministic": None})
        results.append(item)
    report = {"schema_version": "1.0", "phase": "12L", "runtime": {"python": __import__("sys").version, "scikit_learn": sklearn.__version__}, "artifacts": results, "equivalence_claim": False, "limitations": ["Serialized artifacts declare scikit-learn 1.6.1 while the isolated runtime is 1.8.0.", "No exact training reference outputs were available, so cross-version numerical equivalence is not claimed.", "Original artifacts were only loaded and inferred; they were not rewritten."]}
    output = ROOT / "reports/model_compatibility_verification_v1.json"
    output.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(json.dumps({"artifacts": len(results), "all_finite": all(item.get("finite_output") is not False for item in results), "all_deterministic": all(item.get("deterministic") is not False for item in results), "warning_count": sum(len(item["warnings"]) for item in results)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
