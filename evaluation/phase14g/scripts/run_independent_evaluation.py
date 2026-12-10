"""Run only when an independently approved human-labelled benchmark passes the gate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


SCREENING_METRICS = ["macro_f1", "per_class_precision_recall", "false_positive_rate", "ndcg_at_5", "ndcg_at_10", "recall_at_5", "recall_at_10", "mrr", "ranking_coverage", "abstention_rate", "evidence_accuracy", "inference_latency_seconds", "peak_memory_bytes"]
INTEGRITY_METRICS = ["claim_extraction_precision", "claim_extraction_recall", "evidence_offset_accuracy", "relevant_claim_pair_recall", "recall_at_k", "contradiction_precision", "contradiction_recall", "false_positive_rate", "review_signal_precision", "review_signal_recall", "insufficient_evidence_handling", "document_level_performance", "abstention_coverage", "inference_latency_seconds", "peak_memory_bytes"]


def pending(track: str, records: int, reason: str) -> dict:
    metrics = SCREENING_METRICS if track == "screening" else INTEGRITY_METRICS
    return {"schema_version": f"{track}_independent_evaluation_v1", "track": track, "status": "blocked", "evaluation_eligible": False, "records": records, "metrics": {name: None for name in metrics}, "reason": reason, "human_review_required": True, "synthetic_results_excluded": True, "automatic_rejection": False, "fraud_verdict": None if track == "integrity" else "not_applicable"}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--screening", type=Path)
    parser.add_argument("--integrity", type=Path)
    parser.add_argument("--screening-output", type=Path, required=True)
    parser.add_argument("--integrity-output", type=Path, required=True)
    args = parser.parse_args()
    reason = "No independently approved, consented, anonymized human-labelled benchmark was supplied; synthetic records cannot be used as a substitute."
    screening_count = 0
    integrity_count = 0
    if args.screening and args.screening.exists():
        screening_count = sum(1 for line in args.screening.read_text(encoding="utf-8").splitlines() if line.strip())
        reason = "Input exists but must pass provenance, privacy, group-leakage and human-label validation before metrics can be reported."
    if args.integrity and args.integrity.exists():
        integrity_count = sum(1 for line in args.integrity.read_text(encoding="utf-8").splitlines() if line.strip())
    outputs = [(args.screening_output, pending("screening", screening_count, reason)), (args.integrity_output, pending("integrity", integrity_count, reason))]
    for path, value in outputs:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "blocked", "screening_records": screening_count, "integrity_records": integrity_count, "reason": reason}, indent=2))


if __name__ == "__main__":
    main()

