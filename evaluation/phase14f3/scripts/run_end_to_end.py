from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--matrix", type=Path, default=ROOT / "evaluation/phase14f3/cache/screening_feature_matrix_v1.npz")
    parser.add_argument("--e2e", type=Path, default=ROOT / "evaluation/phase14f3/data/screening_end_to_end_fictional_v1.jsonl")
    parser.add_argument("--checkpoint", type=Path, default=ROOT / "evaluation/phase14f3/checkpoints/histogram_gradient_boosting_v1.joblib")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/screening_end_to_end_evaluation_v2.json")
    args = parser.parse_args()
    rows = read(args.e2e)
    data = np.load(args.matrix)
    matrix = data["features"][-len(rows) :]
    model = joblib.load(args.checkpoint)
    started = time.perf_counter()
    scores = model.predict_proba(matrix)[:, 1]
    ordered = sorted(zip(rows, scores.tolist()), key=lambda item: (-item[1], str(item[0].get("case_id"))))
    cases = []
    for position, (row, score) in enumerate(ordered, start=1):
        cases.append({"case_id": row["case_id"], "research_order_position": position, "experimental_score": float(score), "status": "evidence_review", "review_required": True, "reference_label_for_validation_only": int(row["label"]), "candidate_rejection": False})
    report = {"schema_version": "screening_end_to_end_evaluation_v2", "scope": "fictional_local_end_to_end_screening_cases", "cases": cases, "runtime": {"model_scoring_seconds": round(time.perf_counter() - started, 6), "device": "cpu", "checkpoint": str(args.checkpoint.relative_to(ROOT)).replace("\\", "/")}, "synthetic_only": True, "evaluation_eligible": False, "limitations": ["The order is a research diagnostic over fictional cases, not a hiring decision or probability.", "All cases remain evidence_review and no automatic rejection is performed.", "Reference labels are synthetic functional fixtures, not human ground truth."]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
