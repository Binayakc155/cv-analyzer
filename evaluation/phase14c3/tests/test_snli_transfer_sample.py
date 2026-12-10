import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "evaluation" / "phase14c3" / "scripts" / "validate_snli_transfer_sample.py"
DATASET = ROOT / "evaluation" / "phase14c3" / "acquired" / "snli_transfer" / "prepared" / "snli_transfer_sample_v1.jsonl"


def test_snli_transfer_sample_preserves_labels():
    if not DATASET.exists():
        return
    result = subprocess.run([sys.executable, str(SCRIPT), str(DATASET)], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(result.stdout)
    assert report["records"] > 0
    assert report["evaluation_eligible"] == 0
