import importlib.util
from pathlib import Path


def _engine_module():
    path = Path(__file__).resolve().parents[1] / "models/ranking_engine_v1/ranking_engine.py"
    spec = importlib.util.spec_from_file_location("ranking_engine_confirmation_test", path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def test_confirmed_preferred_only_requirements_can_be_ranked():
    module = _engine_module()
    groups = {"mandatory": [], "preferred": ["python"]}
    assert module.evidence_gate(False, [{"skill_id": "python", "category": "preferred"}], groups, [], []) is False


def test_unconfirmed_or_ambiguous_resume_remains_review_only():
    module = _engine_module()
    groups = {"mandatory": [], "preferred": ["python"]}
    assert module.evidence_gate(False, None, groups, [], []) is True
    assert module.evidence_gate(False, [{"skill_id": "python", "category": "preferred"}], groups, [], ["python"]) is True


def test_confirmed_requirements_do_not_turn_match_score_into_ranker_score():
    scoring = importlib.util.spec_from_file_location(
        "matching_score_test",
        Path(__file__).resolve().parents[1] / "models/matching_score_v1/scoring.py",
    )
    assert scoring and scoring.loader
    module = importlib.util.module_from_spec(scoring)
    scoring.loader.exec_module(module)
    result = module.score(
        [{"skill_id": "python", "positive_claim": True, "status": "experienced"}],
        [{"skill_id": "python", "category": "mandatory"}],
        cosine=0.8,
        context=0.7,
    )
    assert result["score"] is not None
    assert 0 <= result["score"] <= 100
    assert result["matched_ids"] == ["python"]
