from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from evaluation.phase14f1.src.engine_v2 import AdvancedCVIntegrityEngineV2Semantic
from evaluation.phase14f1.src.nli_adapter import LocalNLIAdapter


CASES = [
    ("The experience section says Alex worked at Maple Analytics from 2020 to 2022. The summary says Alex never worked there.", "synthetic_conflicting_experience"),
    ("Alex worked at Northstar Systems from 2020 to 2022. Alex developed reporting dashboards during that role.", "synthetic_consistent_claims"),
    ("Alex is interested in learning Kubernetes. No production Kubernetes work is described.", "synthetic_aspirational_claim"),
]


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--model-dir", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"; os.environ["TRANSFORMERS_OFFLINE"] = "1"
    process = psutil.Process(); before = process.memory_info().rss; adapter = LocalNLIAdapter(args.model_dir, batch_size=4)
    engine = AdvancedCVIntegrityEngineV2Semantic(knowledge_path=ROOT / "evaluation/phase14e/knowledge/technology_release_dates_v1.json", anomaly_model_dir=None, nli_adapter=adapter)
    started = time.perf_counter(); results = []
    for text, case_id in CASES:
        result = engine.analyze_resume(text, case_id)
        results.append({"case_id": case_id, "assessment_status": result["assessment"]["status"], "nli_pairs": result["semantic_nli_pairs"], "nli_findings": result["semantic_nli_findings"], "review_required": result["review_required"], "fraud_verdict": result["fraud_verdict"], "model_provenance": result["model_provenance"]})
    baseline_path = ROOT / "reports/integrity_semantic_integration_v1.json"
    baseline = json.loads(baseline_path.read_text(encoding="utf-8")) if baseline_path.exists() else {}
    report = {**baseline, "schema_version": "integrity_semantic_integration_v1", "pretrained_nli_integration": {"status": "verified", "cases": results, "case_count": len(results), "elapsed_seconds": round(time.perf_counter() - started, 6), "rss_before_bytes": before, "rss_after_bytes": process.memory_info().rss, "rss_delta_bytes": process.memory_info().rss - before, "offline": True, "cpu_only": True}, "safety_invariants": {"fraud_verdict_always_null": all(item["fraud_verdict"] is None for item in results), "review_required_always_true": all(item["review_required"] for item in results), "application_integration": False}}
    report.setdefault("warnings", []).extend(["The semantic adapter is research-only and has not been connected to backend APIs.", "The cases are fictional smoke tests, not an evaluation set or human ground truth."])
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8"); print(json.dumps(report, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
