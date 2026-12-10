from __future__ import annotations

import argparse
import gc
import json
import sys
import time
from collections import Counter
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[3]
PROCESS = psutil.Process()


def read(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--output", type=Path, default=ROOT / "reports/screening_neural_ranking_probe_v1.json"); args = parser.parse_args()
    records = read(ROOT / "evaluation/phase14c4/screening/screening_relevance_v2.jsonl")
    first_job = records[0]["job_group_id"]
    selected = [row for row in records if row["job_group_id"] == first_job][:20]
    result = {"schema_version": "screening_neural_ranking_probe_v1", "status": "blocked", "job_group_id": first_job, "candidate_count": len(selected), "device": "cpu", "local_artifacts_only": True, "rss_before_bytes": PROCESS.memory_info().rss}
    started = time.perf_counter()
    try:
        sys.path.insert(0, str(ROOT))
        from models.ranking_engine_v1.ranking_engine import RankingEngine
        engine = RankingEngine(ROOT)
        result["load_and_init_seconds"] = round(time.perf_counter() - started, 4)
        candidates = [{"candidate_id": row["candidate_group_id"], "text": row["resume_text"]} for row in selected]
        inference_start = time.perf_counter(); output = engine.rank(selected[0]["job_text"], candidates, top_k=min(10, len(candidates))); result["inference_seconds"] = round(time.perf_counter() - inference_start, 4)
        result.update({"status": "passed", "rss_after_bytes": PROCESS.memory_info().rss, "rss_delta_bytes": PROCESS.memory_info().rss - result["rss_before_bytes"], "status_counts": dict(Counter(row.get("status") for row in output["candidates"])), "ranked_count": sum(row.get("experimental_rank") is not None for row in output["candidates"]), "candidate_output_count": len(output["candidates"]), "prototype_only": output.get("prototype_only"), "review_required": output.get("review_required"), "warnings": ["Single-job bounded probe; not a ranking quality benchmark.", "Existing synthetic calibration output is not a hiring probability."]})
    except Exception as exc:
        result.update({"error_type": type(exc).__name__, "error": str(exc), "load_and_init_seconds": round(time.perf_counter() - started, 4), "rss_after_bytes": PROCESS.memory_info().rss, "rss_delta_bytes": PROCESS.memory_info().rss - result["rss_before_bytes"]})
    finally:
        gc.collect()
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8"); print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
