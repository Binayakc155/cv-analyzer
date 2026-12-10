from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from evaluation.phase14f3.src.metrics import calibration_metrics


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = read_jsonl(args.predictions)
    models = sorted({row["model"] for row in rows})
    result = {}
    for model in models:
        validation = [row for row in rows if row["model"] == model and row["split"] == "validation"]
        test = [row for row in rows if row["model"] == model and row["split"] == "test"]
        y_val = np.asarray([int(row["label"]) for row in validation])
        y_test = np.asarray([int(row["label"]) for row in test])
        raw_val = np.asarray([float(row["score"]) for row in validation])
        raw_test = np.asarray([float(row["score"]) for row in test])
        low, high = float(raw_val.min()), float(raw_val.max())
        normalized_val = (raw_val - low) / max(high - low, 1e-9)
        normalized_test = (raw_test - low) / max(high - low, 1e-9)
        logistic = LogisticRegression(max_iter=500, class_weight="balanced").fit(normalized_val.reshape(-1, 1), y_val)
        isotonic = IsotonicRegression(out_of_bounds="clip").fit(normalized_val, y_val)
        logistic_probs = logistic.predict_proba(normalized_test.reshape(-1, 1))[:, 1]
        isotonic_probs = isotonic.predict(normalized_test)
        result[model] = {
            "validation_records": len(validation),
            "test_records": len(test),
            "raw_score_scale": {"min_validation": low, "max_validation": high},
            "platt_scaling_test": calibration_metrics(y_test, logistic_probs),
            "isotonic_scaling_test": calibration_metrics(y_test, isotonic_probs),
            "coverage_at_abstention": [{"lower": lower, "upper": upper, "coverage": float(((logistic_probs < lower) | (logistic_probs > upper)).mean())} for lower, upper in ((0.2, 0.8), (0.1, 0.9))],
        }
    report = {
        "schema_version": "screening_calibration_v2",
        "models": result,
        "calibration_split_policy": "validation fit; test measured once",
        "synthetic_only": True,
        "evaluation_eligible": False,
        "warnings": ["Calibration is measured on synthetic grouped data only.", "Calibrated relevance is not a hiring probability."],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "models": len(result)}, indent=2))


if __name__ == "__main__":
    main()
