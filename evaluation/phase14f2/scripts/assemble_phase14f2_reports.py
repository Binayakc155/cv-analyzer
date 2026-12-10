from __future__ import annotations

import argparse
import json
from pathlib import Path


def read(path: Path): return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"status": "missing", "path": str(path)}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--training", type=Path, required=True); parser.add_argument("--evaluation", type=Path, required=True); parser.add_argument("--baselines", type=Path, required=True); parser.add_argument("--comparison", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args()
    report = read(args.evaluation); report.update({"schema_version": "nli_finetuning_experiments_v1", "training": read(args.training), "baseline_components": read(args.baselines), "advanced_comparison": read(args.comparison), "synthetic_only": True, "evaluation_eligible": False, "selection_rule": "validation only; final challenge untouched"}); args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8"); print(json.dumps({"schema_version": report["schema_version"], "training_status": report["training"].get("status"), "evaluation_keys": list(report.get("results", {}).keys()), "baseline_keys": list(report.get("baseline_components", {}).get("models", {}).keys())}, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
