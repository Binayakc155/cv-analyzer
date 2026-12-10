import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "evaluation/phase14d2/src"))
from phase14d2.fairness import remove_personal_identifiers


def test_personal_identifier_removal_preserves_job_evidence():
    cleaned = remove_personal_identifiers("Name: Alex Morgan\nEmail: alex@example.invalid\nPython Docker services")
    assert "Alex Morgan" not in cleaned
    assert "Python Docker services" in cleaned

