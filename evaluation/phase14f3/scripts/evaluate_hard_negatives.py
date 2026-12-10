from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--hybrid-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    predictions = read_jsonl(args.predictions)
    challenge = {row["record_id"]: row for row in read_jsonl(ROOT / "evaluation/phase14f3/data/screening_final_challenge_v1.jsonl")}
    hybrid = json.loads(args.hybrid_report.read_text(encoding="utf-8"))
    thresholds = {name: info.get("threshold_from_validation", 0.5) for name, info in hybrid["models"].items()}
    by_model: defaultdict[str, list[dict]] = defaultdict(list)
    for prediction in predictions:
        if prediction["split"] == "challenge":
            by_model[prediction["model"]].append(prediction)
    results = {}
    for model, rows in by_model.items():
        threshold = thresholds.get(model, 0.5)
        categories: defaultdict[str, list[dict]] = defaultdict(list)
        for row in rows:
            categories[challenge[row["record_id"]]["construction_reason"]].append(row)
        category_results = {}
        for category, values in categories.items():
            labels = np.asarray([int(item.get("label", 0)) for item in values])
            predicted = np.asarray([float(item["score"]) >= threshold for item in values])
            negative = labels == 0
            positive = labels == 1
            category_results[category] = {
                "records": len(values),
                "label": "negative" if negative.all() else "positive" if positive.all() else "mixed",
                "false_positive_rate": float(predicted[negative].mean()) if negative.any() else None,
                "positive_recall": float(predicted[positive].mean()) if positive.any() else None,
                "mean_score": float(np.asarray([item["score"] for item in values]).mean()),
            }
        labels = np.asarray([int(item.get("label", 0)) for item in rows])
        predicted = np.asarray([float(item["score"]) >= threshold for item in rows])
        results[model] = {
            "threshold_from_validation": threshold,
            "records": len(rows),
            "overall_false_positive_rate": float(predicted[labels == 0].mean()),
            "overall_positive_recall": float(predicted[labels == 1].mean()),
            "category_results": category_results,
        }
    report = {
        "schema_version": "screening_hard_negative_evaluation_v2",
        "benchmark": "phase14f3_four_style_synthetic_challenge",
        "records": len(challenge),
        "models": results,
        "historical_comparison": {
            "phase14d2_reported_rate": 0.148,
            "comparable": False,
            "reason": "The historical 14.8% rate used a different source, construction metadata and evaluation definition; it is not merged with this challenge result.",
        },
        "synthetic_only": True,
        "evaluation_eligible": False,
        "warnings": ["Challenge labels are synthetic and not human ground truth.", "False-positive rates are research diagnostics, not candidate rejection rules."],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
