import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "evaluation/phase14d2/src"))
from phase14d2.structured import StructuredIntelligence, education_match, merge_intervals, parse_employment_intervals


def test_explicit_intervals_and_unknown_dates():
    intervals = parse_employment_intervals("Backend Engineer 2019 - 2021; Consultant 2022 to present")
    assert len(intervals) == 2
    assert intervals[1].end_year is None
    assert intervals[1].uncertain is True


def test_education_missing_is_unknown():
    assert education_match(None, "BSc")["value"] is None


def test_structured_adapter_preserves_unknowns():
    output = StructuredIntelligence().analyze({"resume_text": "Engineer", "role": "Engineer"}, {"job_text": "Engineer", "job_title": "Engineer"})
    assert output["education"]["status"] == "unknown"
    assert output["ner"]["status"] == "not_requested"
    assert output["review_required"] is True

