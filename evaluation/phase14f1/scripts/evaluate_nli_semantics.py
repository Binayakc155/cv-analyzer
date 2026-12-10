from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import psutil
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from evaluation.phase14f1.src.nli_adapter import LocalNLIAdapter


LABELS = ["entailment", "contradiction", "neutral"]


def metrics(actual: list[str], predicted: list[str]) -> dict:
    matrix = confusion_matrix(actual, predicted, labels=LABELS).tolist()
    return {
        "labels": LABELS,
        "macro_f1": float(f1_score(actual, predicted, labels=LABELS, average="macro", zero_division=0)),
        "contradiction_precision": float(precision_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[1]),
        "contradiction_recall": float(recall_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[1]),
        "neutral_precision": float(precision_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[2]),
        "neutral_recall": float(recall_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[2]),
        "confusion_matrix": matrix,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--batch-size", type=int, default=4)
    args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    rows = [json.loads(line) for line in args.dataset.read_text(encoding="utf-8").splitlines() if line.strip()]
    test = [row for row in rows if row["split"] == "test"]
    process = psutil.Process()
    rss_before = process.memory_info().rss
    adapter = LocalNLIAdapter(args.model_dir, batch_size=args.batch_size)
    pairs = [(row["premise"], row["hypothesis"]) for row in test]
    started = time.perf_counter()
    predictions = adapter.predict(pairs)
    elapsed = time.perf_counter() - started
    actual = [row["label"] for row in test]
    predicted = [row["label"] for row in predictions]
    category = defaultdict(lambda: {"actual": [], "predicted": []})
    for row, pred in zip(test, predicted):
        category[row["category"]]["actual"].append(row["label"])
        category[row["category"]]["predicted"].append(pred)
    category_metrics = {name: metrics(value["actual"], value["predicted"]) for name, value in sorted(category.items())}
    result = {
        "schema_version": "nli_semantic_evaluation_v1",
        "model": {"path": str(args.model_dir), "offline": True, "batch_size": args.batch_size, "load_seconds": adapter.load_seconds, "id_to_label": adapter.id_to_label},
        "dataset": {"path": str(args.dataset), "total_records": len(rows), "test_records": len(test), "synthetic_only": True, "human_labels": False, "evaluation_eligible": False, "template_family_separated": True},
        "test_metrics": metrics(actual, predicted),
        "category_metrics": category_metrics,
        "resource_observation": {"inference_seconds": round(elapsed, 6), "inference_seconds_per_pair": round(elapsed / max(len(test), 1), 6), "rss_before_bytes": rss_before, "rss_after_bytes": process.memory_info().rss, "rss_delta_bytes": process.memory_info().rss - rss_before, "cpu_only": True, "gpu_verified": False},
        "warnings": ["This is a synthetic development benchmark, not human-labelled evidence.", "NLI scores are model outputs for research analysis, not fraud probabilities or hiring decisions.", "Contradiction output remains a review signal and requires contextual and human verification."],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
