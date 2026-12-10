from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "evaluation" / "phase14e"))
from src.engine import AdvancedCVIntegrityEngineV2


def stage(row: dict, result: dict) -> str:
    claims = result.get("claims", [])
    if not claims:
        return "claim_extraction_failure"
    if not result.get("claim_pairs"):
        return "claim_pair_retrieval_failure"
    category = row.get("category", "").lower()
    if any(token in category for token in ("duration", "date", "timeline", "technology", "project")) and not result.get("temporal_findings") and not result.get("knowledge_findings"):
        return "temporal_or_knowledge_reasoning_gap"
    if any(token in category for token in ("semantic", "skill", "education", "certification", "cross", "conflict", "numeric")) and not result.get("semantic_findings") and not result.get("cross_section_findings"):
        return "semantic_or_cross_section_gap"
    if result.get("assessment", {}).get("status") in {"no_contradiction_detected", "insufficient_evidence"}:
        return "aggregation_or_abstention_gap"
    return "other"


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--dataset", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args()
    rows = [json.loads(line) for line in args.dataset.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = [row for row in rows if row.get("split") in {"test", "validation"}]
    engine = AdvancedCVIntegrityEngineV2(knowledge_path=ROOT / "evaluation/phase14e/knowledge/technology_release_dates_v1.json", anomaly_model_dir=None)
    started = time.perf_counter(); failures = []; category_counts = defaultdict(Counter); status_counts = Counter()
    for row in rows:
        result = engine.analyze_resume(row["text"], row["record_id"])
        predicted = result["assessment"]["status"]
        status_counts[predicted] += 1
        contradiction_detected = predicted == "evidence_supported_contradiction"
        expected_contradiction = row.get("relation") == "contradicts"
        if expected_contradiction and not contradiction_detected:
            reason = stage(row, result); failures.append({"record_id": row["record_id"], "category": row.get("category"), "predicted_status": predicted, "failure_stage": reason}); category_counts[row.get("category", "unknown")][reason] += 1
    contradiction_rows = [row for row in rows if row.get("relation") == "contradicts"]
    detected = len(contradiction_rows) - len(failures)
    report = {
        "schema_version": "integrity_recall_diagnostics_v1",
        "dataset": str(args.dataset),
        "records_analyzed": len(rows),
        "contradiction_records": len(contradiction_rows),
        "contradiction_detected": detected,
        "contradiction_recall": detected / max(len(contradiction_rows), 1),
        "prior_reported_contradiction_recall": 0.07766990291262135,
        "baseline_engine": "AdvancedCVIntegrityEngineV2 with lexical semantic layer; anomaly model disabled for diagnosis",
        "failure_stage_counts": dict(Counter(item["failure_stage"] for item in failures)),
        "category_failure_counts": {key: dict(value) for key, value in sorted(category_counts.items())},
        "predicted_status_counts": dict(status_counts),
        "sample_failures": failures[:40],
        "elapsed_seconds": round(time.perf_counter() - started, 6),
        "interpretation": ["This diagnosis is on synthetic records and cannot establish real-world error rates.", "The existing engine reports review observations; it does not issue fraud or genuine decisions.", "The low recall is consistent with conservative aggregation and a lexical semantic layer that does not reason over numeric, temporal or cross-section claims reliably."],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8"); print(json.dumps(report, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
