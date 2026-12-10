from __future__ import annotations

import argparse
import json
from pathlib import Path


REQUIRED = {"schema_version", "scope", "dataset", "environment", "models"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    report = json.loads(args.report.read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "phase14d_benchmark_manifest_v1"
    assert report["schema_version"] == "advanced_screening_experiments_v2"
    assert REQUIRED <= report.keys()
    assert report["dataset"]["synthetic"] is True
    assert report["dataset"]["independent_evaluation"] is False
    assert manifest["candidate_group_split_leakage"] == 0
    assert manifest["job_group_split_leakage"] == 0
    assert manifest["near_duplicate_prefix_bucket_count"] >= 0
    print("Phase 14D manifest/report validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
