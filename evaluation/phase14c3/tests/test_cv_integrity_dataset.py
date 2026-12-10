import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "evaluation" / "phase14c3" / "scripts" / "validate_cv_integrity_dataset.py"
DATASET = ROOT / "evaluation" / "phase14c3" / "integrity" / "cv_integrity_pilot_v1.jsonl"


def test_integrity_pilot_offsets_and_provenance():
    result = subprocess.run([sys.executable, str(SCRIPT), str(DATASET)], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(result.stdout)
    assert report["records"] == 16
    assert report["human_labels"] == 0
    assert report["evaluation_eligible"] == 0
