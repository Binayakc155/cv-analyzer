"""Materialize the standalone Phase 14F-2 ablation report from robustness evidence."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--robustness", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    robustness = json.loads(args.robustness.read_text(encoding="utf-8"))
    report = {
        "schema_version": "integrity_ablation_v2",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "benchmark": robustness.get("benchmark"),
        "records": robustness.get("records"),
        "synthetic_only": robustness.get("synthetic_only", True),
        "evaluation_eligible": robustness.get("evaluation_eligible", False),
        "ablation": robustness.get("ablation", {}),
        "anomaly_ablation": robustness.get("anomaly_ablation", {}),
        "interpretation": {
            "primary_metric": "contradiction precision and recall with binary macro F1 as a compact ablation summary",
            "decision_policy": "strong deterministic findings remain explainable; weak anomaly signals are not definitive decisions",
            "autoencoder_use": "experimental signal only; excluded from definitive contradiction decisions",
        },
        "warnings": [
            "Ablation records are synthetic and do not establish real-world performance.",
            "The autoencoder result is an incremental research observation, not a fraud indicator.",
            "No ablation result represents a fraud probability, hiring probability or production qualification.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "output": str(args.output), "records": report["records"]}, indent=2))


if __name__ == "__main__":
    main()
