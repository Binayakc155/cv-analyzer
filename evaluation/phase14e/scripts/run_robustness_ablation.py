from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "evaluation" / "phase14e"))
from src.engine import AdvancedCVIntegrityEngineV2


def label(status: str) -> str:
    return {"evidence_supported_contradiction": "contradicts", "potential_inconsistency": "unknown", "no_contradiction_detected": "consistent", "insufficient_evidence": "unknown"}[status]


def score(rows):
    actual = Counter(row["relation"] for row in rows); predicted = Counter(row["predicted"] for row in rows)
    correct = sum(row["relation"] == row["predicted"] for row in rows)
    return {"records": len(rows), "accuracy": correct / max(len(rows), 1), "actual_counts": dict(actual), "predicted_counts": dict(predicted)}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--challenge", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args()
    records = [json.loads(line) for line in args.challenge.read_text(encoding="utf-8").splitlines() if line.strip()]
    engine = AdvancedCVIntegrityEngineV2(ROOT / "evaluation/phase14e/knowledge/technology_release_dates_v1.json", ROOT / "models/anomaly_final_v1")
    full = []; no_temporal = []; no_semantic = []; no_document = []
    for row in records:
        result = engine.analyze_resume(row["text"], row["record_id"]); assessment = result["assessment"]
        full.append({"relation": row["relation"], "predicted": label(assessment["status"])})
        findings = result["assessment"]
        no_temporal_status = "evidence_supported_contradiction" if findings["evidence_supported_contradictions"] and not all(f["method"] == "deterministic_temporal_rule" for f in findings["evidence_supported_contradictions"]) else ("potential_inconsistency" if findings["potential_inconsistencies"] else "no_contradiction_detected")
        no_temporal.append({"relation": row["relation"], "predicted": label(no_temporal_status)})
        no_semantic_status = "evidence_supported_contradiction" if findings["evidence_supported_contradictions"] else ("potential_inconsistency" if any(f["method"] not in {"lexical_heuristic_not_nli"} for f in findings["potential_inconsistencies"]) else "no_contradiction_detected")
        no_semantic.append({"relation": row["relation"], "predicted": label(no_semantic_status)})
        no_document_status = "evidence_supported_contradiction" if findings["evidence_supported_contradictions"] else ("potential_inconsistency" if any(f["method"] != "document_signal" for f in findings["potential_inconsistencies"]) else "no_contradiction_detected")
        no_document.append({"relation": row["relation"], "predicted": label(no_document_status)})
    report = {"schema_version": "cv_integrity_robustness_v2", "dataset": str(args.challenge), "synthetic_only": True, "robustness_slices": {category: score([item for item, source in zip(full, records) if source["category"] == category]) for category in sorted({row["category"] for row in records})}, "ablation": {"full_engine": score(full), "without_temporal_rules": score(no_temporal), "without_semantic_layer": score(no_semantic), "without_document_signals": score(no_document)}, "warnings": ["Challenge labels are synthetic development labels.", "Ablation is a bounded functional contribution study, not an independent model evaluation."]}
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8"); print(json.dumps(report, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
