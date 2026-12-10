from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import psutil
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score

ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from evaluation.phase14f1.src.nli_adapter import LocalNLIAdapter

LABELS = ["entailment", "contradiction", "neutral"]


def load(path: Path) -> list[dict]: return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def metrics(actual: list[str], predicted: list[str]) -> dict:
    return {"labels": LABELS, "macro_f1": float(f1_score(actual, predicted, labels=LABELS, average="macro", zero_division=0)), "contradiction_precision": float(precision_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[1]), "contradiction_recall": float(recall_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[1]), "neutral_precision": float(precision_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[2]), "neutral_recall": float(recall_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[2]), "confusion_matrix": confusion_matrix(actual, predicted, labels=LABELS).tolist()}


def run(name: str, path: Path, rows: list[dict]) -> dict:
    process = psutil.Process(); before = process.memory_info().rss; adapter = LocalNLIAdapter(path, batch_size=2, model_name=name, verified_pretrained=True); started = time.perf_counter(); outputs = adapter.predict([(row["premise"], row["hypothesis"]) for row in rows]); elapsed = time.perf_counter() - started; predicted = [output["label"] for output in outputs]; result = {"model": name, "path": str(path), "records": len(rows), "metrics": metrics([row["expected_label"] for row in rows], predicted), "load_seconds": adapter.load_seconds, "inference_seconds": round(elapsed, 6), "inference_seconds_per_pair": round(elapsed / max(len(rows), 1), 6), "rss_before_bytes": before, "rss_after_bytes": process.memory_info().rss, "rss_delta_bytes": process.memory_info().rss - before, "cpu_only": True, "offline": True}; adapter.release(); return result


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--challenge", type=Path, required=True); parser.add_argument("--minilm", type=Path, required=True); parser.add_argument("--deberta", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args(); rows = load(args.challenge)
    report = {"schema_version": "nli_advanced_model_comparison_v1", "benchmark": str(args.challenge), "records": len(rows), "synthetic_only": True, "evaluation_eligible": False, "selection": "bounded pretrained comparison; no fine-tuning or final application selection"}
    report["models"] = {"minilm": run("cross-encoder/nli-MiniLM2-L6-H768", args.minilm, rows), "deberta_v3_small": run("cross-encoder/nli-deberta-v3-small", args.deberta, rows)}
    report["warnings"] = ["The final challenge is synthetic and intentionally small; results do not establish real-world performance.", "General NLI models are not CV integrity models and their outputs remain review signals."]
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8"); print(json.dumps(report, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
