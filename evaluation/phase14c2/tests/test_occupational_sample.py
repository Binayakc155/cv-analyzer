import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "evaluation" / "phase14c2" / "scripts" / "validate_occupational_sample.py"


def test_occupational_pilot_is_reference_only():
    sample = ROOT / "evaluation" / "phase14c2" / "acquired" / "prepared" / "onet_occupation_sample_v1.jsonl"
    if not sample.exists():
        return
    result = subprocess.run([sys.executable, str(SCRIPT), str(sample)], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(result.stdout)
    assert report["evaluation_eligible_records"] == 0
