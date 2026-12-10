from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "evaluation" / "phase14e"))
from src.engine import AdvancedCVIntegrityEngineV2


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--challenge", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.challenge.read_text(encoding="utf-8").splitlines() if line.strip()]
    engine = AdvancedCVIntegrityEngineV2(ROOT / "evaluation/phase14e/knowledge/technology_release_dates_v1.json", ROOT / "models/anomaly_final_v1")
    results = []
    for row in rows:
        started = time.perf_counter(); payload = engine.analyze_resume(row["text"], row["record_id"])
        results.append({"record_id": row["record_id"], "category": row["category"], "expected_relation": row["relation"], "status": payload["assessment"]["status"], "claim_count": len(payload["claims"]), "pair_count": len(payload["claim_pairs"]), "finding_count": sum(len(payload[key]) for key in ("temporal_findings", "semantic_findings", "knowledge_findings", "anomaly_signals")), "offsets_valid": all(row["text"][claim["start"]:claim["end"]] == claim["text"] for claim in payload["claims"]), "review_required": payload["review_required"], "fraud_verdict": payload["fraud_verdict"], "autoencoder_status": payload["experimental_autoencoder"]["status"], "seconds": round(time.perf_counter() - started, 6)})
    report = {"schema_version": "cv_integrity_end_to_end_verification_v1", "engine": "AdvancedCVIntegrityEngineV2", "records": len(results), "passed_inference_cases": sum(1 for row in results if row["offsets_valid"] and row["review_required"] and row["fraud_verdict"] is None), "results": results, "memory_after_bytes": psutil.Process().memory_info().rss, "synthetic_only": True, "status": "passed" if all(row["offsets_valid"] for row in results) else "failed", "limitations": ["Synthetic fictional challenge only.", "No pretrained NLI model was available locally.", "No external verification or fraud/genuine verdict is produced."]}
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8"); print(json.dumps(report, indent=2)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
