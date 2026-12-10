import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "evaluation/phase14d/src"))
from phase14d.contracts import FeatureVector, validate_feature_vector
from phase14d.engine import AdvancedScreeningEngineV2
from phase14d.fusion import weighted_fusion


def sample():
    return {"candidate_group_id": "R1", "resume_text": "Backend Engineer Python Docker", "resume_skills": ["Python", "Docker"], "years_experience": 4, "education": "BSc", "role": "Backend Engineer"}, {"job_group_id": "J1", "job_text": "Backend Engineer Python Docker", "mandatory_skills": ["Python"], "preferred_skills": ["Docker"], "required_years": 3, "required_education": "BSc", "job_title": "Backend Engineer"}


def test_feature_contract_rejects_unknown_or_out_of_range():
    with pytest.raises(ValueError):
        validate_feature_vector(FeatureVector({"not_a_feature": 0.4}, ("not_a_feature",), ()))
    with pytest.raises(ValueError):
        validate_feature_vector(FeatureVector({"lexical_similarity": 1.2}, ("lexical_similarity",), ()))


def test_engine_scores_and_explains_without_semantic_model():
    resume, job = sample()
    engine = AdvancedScreeningEngineV2()
    result = engine.score_candidate(engine.analyze_resume(resume), engine.analyze_job(job))
    assert result.score is not None
    assert result.components["semantic_similarity"] is None
    assert result.review_required is True
    assert engine.explain_result(result)["automatic_rejection"] is False


def test_weighted_fusion_renormalizes_missing_components():
    score, details = weighted_fusion(FeatureVector({"lexical_similarity": 1.0, "semantic_similarity": None}, ("lexical_similarity",), ("semantic_similarity",)))
    assert score == 1.0
    assert details["renormalized"] is True


def test_phase14d_source_dataset_is_synthetic():
    path = ROOT / "evaluation/phase14c4/screening/screening_relevance_v2.jsonl"
    row = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
    assert row["evaluation_eligible"] is False
    assert row["human_label"] is False

