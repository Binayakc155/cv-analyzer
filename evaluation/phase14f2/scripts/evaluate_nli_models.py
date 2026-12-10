from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import psutil
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score

import sys
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from evaluation.phase14f1.src.nli_adapter import LocalNLIAdapter

LABELS = ["entailment", "contradiction", "neutral"]


def load(path: Path) -> list[dict]: return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def metrics(actual: list[str], predicted: list[str]) -> dict:
    return {"labels": LABELS, "macro_f1": float(f1_score(actual, predicted, labels=LABELS, average="macro", zero_division=0)), "contradiction_precision": float(precision_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[1]), "contradiction_recall": float(recall_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[1]), "neutral_precision": float(precision_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[2]), "neutral_recall": float(recall_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[2]), "confusion_matrix": confusion_matrix(actual, predicted, labels=LABELS).tolist()}


def evaluate(name: str, model_dir: Path, rows: list[dict], label_field: str, kind: str) -> dict:
    process = psutil.Process(); before = process.memory_info().rss; adapter = LocalNLIAdapter(model_dir, batch_size=4, model_name=name, verified_pretrained=kind == "pretrained")
    pairs = [(row["premise"], row["hypothesis"]) for row in rows]; started = time.perf_counter(); outputs = adapter.predict(pairs); actual = [row[label_field] for row in rows]; predicted = [item["label"] for item in outputs]
    result = {"status": "passed", "model": name, "kind": kind, "model_dir": str(model_dir), "records": len(rows), "metrics": metrics(actual, predicted), "load_seconds": adapter.load_seconds, "inference_seconds": round(time.perf_counter() - started, 6), "inference_seconds_per_pair": round((time.perf_counter() - started) / max(len(rows), 1), 6), "rss_before_bytes": before, "rss_after_bytes": process.memory_info().rss, "rss_delta_bytes": process.memory_info().rss - before, "cpu_only": True, "offline": True}
    adapter.release(); return result


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--base", type=Path, required=True); parser.add_argument("--augmented", type=Path, required=True); parser.add_argument("--challenge", type=Path, required=True); parser.add_argument("--pretrained", type=Path, required=True); parser.add_argument("--finetuned", type=Path, default=None); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args()
    base = load(args.base); augmented = load(args.augmented); challenge = load(args.challenge); validation = [row for row in base if row["split"] == "validation"] + [row for row in augmented if row["split"] == "validation"]
    report = {"schema_version": "nli_finetuning_experiments_v1", "selection_rule": "validation only; final challenge untouched", "synthetic_only": True, "evaluation_eligible": False, "results": {}}
    report["results"]["pretrained_validation"] = evaluate("cross-encoder/nli-MiniLM2-L6-H768", args.pretrained, validation, "label", "pretrained")
    report["results"]["pretrained_final_challenge"] = evaluate("cross-encoder/nli-MiniLM2-L6-H768", args.pretrained, challenge, "expected_label", "pretrained")
    if args.finetuned and args.finetuned.exists():
        report["results"]["finetuned_validation"] = evaluate("phase14f2_minilm_finetuned", args.finetuned, validation, "label", "fine_tuned")
        report["results"]["finetuned_final_challenge"] = evaluate("phase14f2_minilm_finetuned", args.finetuned, challenge, "expected_label", "fine_tuned")
    else:
        report["results"]["finetuned"] = {"status": "blocked", "reason": "No local fine-tuned checkpoint was supplied."}
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8"); print(json.dumps(report, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
