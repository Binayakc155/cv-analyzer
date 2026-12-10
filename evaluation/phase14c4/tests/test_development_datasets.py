from pathlib import Path

from evaluation.phase14c4.scripts.validate_development_datasets import validate_integrity, validate_screening


ROOT = Path(__file__).resolve().parents[3]


def test_screening_development_dataset_is_leakage_safe():
    result = validate_screening(ROOT / "evaluation/phase14c4/screening/screening_relevance_v2.jsonl")
    assert not result["errors"]
    assert result["records"] >= 5000
    assert result["candidate_group_leaks"] == 0
    assert result["job_group_leaks"] == 0


def test_integrity_development_dataset_has_evidence_and_disjoint_groups():
    result = validate_integrity(ROOT / "evaluation/phase14c4/integrity/cv_integrity_development_v2.jsonl")
    assert not result["errors"]
    assert result["records"] == 5000
    assert result["document_group_leaks"] == 0
