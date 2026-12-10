from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import psutil
from sklearn.metrics import precision_score, recall_score

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from evaluation.phase14f4.src.final_integrity_engine import FinalIntegrityResearchEngine


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--challenge", type=Path, default=ROOT / "evaluation/phase14f4/data/frozen_integrity_challenge_v1.jsonl")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/integrity_final_research_evaluation_v3.json")
    args = parser.parse_args()
    rows = read(args.challenge)
    process = psutil.Process()
    before = process.memory_info().rss
    engine = FinalIntegrityResearchEngine(ROOT / "evaluation/phase14f2/checkpoints/minilm_cv_nli/best", ROOT / "models/matching_sbert_v1/frozen_encoder")
    outputs = []
    started = time.perf_counter()
    offset_valid = 0
    for row in rows:
        result = engine.analyze_resume(row["text"], row["record_id"])
        valid = all(row["text"][claim["start"] : claim["end"]] == claim["text"] for claim in result["claims"])
        offset_valid += int(valid)
        strict = bool(result["assessment"]["evidence_supported_contradictions"])
        potential = strict or bool(result["assessment"]["potential_inconsistencies"])
        outputs.append({"record_id": row["record_id"], "category": row["category"], "expected_relation": row["relation"], "predicted_status": result["assessment"]["status"], "strict_contradiction": strict, "review_signal": potential, "claim_count": result["assessment"]["claim_count"], "claim_pair_count": len(result["claim_pairs"]), "retrieval": result.get("retrieval_provenance"), "offsets_valid": valid, "review_required": result["review_required"], "fraud_verdict": result["fraud_verdict"], "inference_seconds": result["inference_seconds"]})
    elapsed = time.perf_counter() - started
    engine.release()
    actual = [int(row["relation"] == "contradicts") for row in rows]
    strict_pred = [int(item["strict_contradiction"]) for item in outputs]
    review_pred = [int(item["review_signal"]) for item in outputs]
    negatives = max(sum(1 - value for value in actual), 1)
    report = {
        "schema_version": "integrity_final_research_evaluation_v3",
        "challenge": {"path": str(args.challenge.relative_to(ROOT)).replace("\\", "/"), "records": len(rows), "sha256": hashlib.sha256(args.challenge.read_bytes()).hexdigest(), "frozen_before_evaluation": True, "synthetic_only": True, "evaluation_eligible": False},
        "pipeline": ["resume", "structured_claim_extraction", "claim_normalization", "hybrid_claim_pair_retrieval", "fine_tuned_minilm_nli", "temporal_and_structured_reasoning", "evidence_validation", "human_review"],
        "claim_extraction": {"offset_accuracy": offset_valid / max(len(rows), 1), "claim_precision": None, "claim_recall": None, "reason": "Frozen complete-CV challenge has no independent human claim annotation; precision/recall are not fabricated."},
        "document_level": {"strict_evidence_supported_contradiction_precision": float(precision_score(actual, strict_pred, zero_division=0)), "strict_evidence_supported_contradiction_recall": float(recall_score(actual, strict_pred, zero_division=0)), "strict_false_positive_rate": sum(pred and not truth for pred, truth in zip(strict_pred, actual)) / negatives, "review_signal_precision": float(precision_score(actual, review_pred, zero_division=0)), "review_signal_recall": float(recall_score(actual, review_pred, zero_division=0)), "all_review_required": all(item["review_required"] for item in outputs)},
        "runtime": {"total_inference_seconds": round(elapsed, 4), "mean_document_seconds": round(elapsed / max(len(rows), 1), 4), "peak_observed_rss_bytes": int(process.memory_info().rss), "rss_delta_bytes": int(process.memory_info().rss - before), "device": "cpu", "local_files_only": True},
        "records": outputs,
        "limitations": ["The challenge labels are synthetic development references, not human ground truth.", "Strict contradiction means evidence-supported rule output; NLI and review signals remain potential observations.", "This run does not establish real-world integrity or fraud detection accuracy.", "No fraud verdict is emitted and no automatic rejection is performed."],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "records": len(rows), "strict": report["document_level"], "runtime": report["runtime"]}, indent=2))


if __name__ == "__main__":
    main()
