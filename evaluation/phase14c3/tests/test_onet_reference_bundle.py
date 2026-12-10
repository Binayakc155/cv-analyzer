import json
from pathlib import Path

from evaluation.phase14c3.scripts.validate_onet_reference_bundle import validate


ROOT = Path(__file__).resolve().parents[3]


def test_onet_reference_bundle_is_checksum_verified_and_unlabeled():
    result = validate(
        ROOT / "evaluation/phase14c3/acquired/onet_reference/manifests/onet_reference_bundle_v1.json",
        ROOT / "evaluation/phase14c3/acquired/onet_reference/prepared/onet_reference_sample_v2.report.json",
    )
    assert result["status"] == "passed"
    assert result["files_checked"] == 8
    assert result["total_bytes"] == 36_081_902
    assert result["prepared_records"] == 1_016
