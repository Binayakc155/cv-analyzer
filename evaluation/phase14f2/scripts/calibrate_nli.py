from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from evaluation.phase14f1.src.nli_adapter import LocalNLIAdapter


def load(path: Path) -> list[dict]: return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def calibration(actual: np.ndarray, scores: np.ndarray) -> dict:
    bins = []
    for lower in np.linspace(0, 0.9, 10):
        upper = lower + 0.1; mask = (scores >= lower) & (scores < upper if upper < 1 else scores <= upper)
        if mask.any(): bins.append({"lower": float(lower), "upper": float(upper), "count": int(mask.sum()), "mean_score": float(scores[mask].mean()), "observed_rate": float(actual[mask].mean())})
    brier = float(np.mean((scores - actual) ** 2)); ece = float(sum(item["count"] * abs(item["mean_score"] - item["observed_rate"]) for item in bins) / max(len(actual), 1))
    operating = []
    for threshold in (0.4, 0.5, 0.6, 0.7, 0.8):
        predicted = scores >= threshold; covered = predicted | (scores < threshold)
        tp = int((predicted & (actual == 1)).sum()); fp = int((predicted & (actual == 0)).sum()); fn = int((~predicted & (actual == 1)).sum())
        operating.append({"contradiction_score_threshold": threshold, "contradiction_precision": tp / max(tp + fp, 1), "contradiction_recall": tp / max(tp + fn, 1), "false_positive_rate": fp / max(int((actual == 0).sum()), 1), "coverage": float(covered.mean()), "abstention_rate": 0.0})
    return {"brier_score": brier, "expected_calibration_error": ece, "reliability_bins": bins, "operating_points": operating, "score_interpretation": "NLI class score only; not a fraud probability."}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--dataset", type=Path, required=True); parser.add_argument("--augmented", type=Path, default=None); parser.add_argument("--model-dir", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args(); os.environ["HF_HUB_OFFLINE"] = "1"; os.environ["TRANSFORMERS_OFFLINE"] = "1"
    rows = [json.loads(line) for line in args.dataset.read_text(encoding="utf-8").splitlines() if line.strip() and json.loads(line).get("split") == "validation"];
    if args.augmented:
        rows += [json.loads(line) for line in args.augmented.read_text(encoding="utf-8").splitlines() if line.strip() and json.loads(line).get("split") == "validation"]
    adapter = LocalNLIAdapter(args.model_dir, batch_size=4, model_name="phase14f2_minilm_finetuned", verified_pretrained=False); outputs = adapter.predict([(row["premise"], row["hypothesis"]) for row in rows]); actual = np.asarray([int(row["label"] == "contradiction") for row in rows]); scores = np.asarray([output["scores"]["contradiction"] for output in outputs]); report = {"schema_version": "integrity_calibration_v2", "dataset": str(args.dataset), "augmented_dataset": str(args.augmented) if args.augmented else None, "records": len(rows), "model": str(args.model_dir), "validation_only": True, "synthetic_only": True, "evaluation_eligible": False, "metrics": calibration(actual, scores), "warnings": ["Calibration is measured on synthetic validation labels only.", "NLI class scores do not represent fraud likelihood or hiring probability."]}; args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8"); print(json.dumps(report, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
