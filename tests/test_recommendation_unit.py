import math

from app.services.recommendation_service import generate_recommendations


def test_offline_hybrid_formula_and_duplicate_presentation():
    result = generate_recommendations(
        "Experienced Python FastAPI developer with SQL.",
        [
            {"job_id": "j1", "title": "Python Engineer", "employer_id": "e1", "description": "Python FastAPI SQL required.", "location": "Remote", "employment_type": "full-time", "content_version": 1, "skills": []},
            {"job_id": "j2", "title": "Duplicate Python Engineer", "employer_id": "e2", "description": "  Python   FastAPI SQL required. ", "location": "Remote", "employment_type": "full-time", "content_version": 1, "skills": []},
        ],
        10,
    )
    assert len(result["jobs"]) == 1
    item = result["jobs"][0]
    expected = 0.25 * item["weighted_skill"] + 0.75 * min(1.0, max(0.0, (item["semantic_cosine"] + 1.0) / 2.0))
    assert math.isclose(item["score"], expected, rel_tol=1e-6)
    assert item["review_required"] is True
    assert result["warning_threshold"] == 0.8713104724884033


def test_empty_catalog_is_safe():
    result = generate_recommendations("Fictional resume", [], 10)
    assert result["jobs"] == []
    assert result["review_required"] is True
