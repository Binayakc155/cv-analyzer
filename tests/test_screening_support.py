from types import SimpleNamespace
from uuid import uuid4

from app.services.screening_support import candidate_details


def test_screening_summary_uses_persisted_profile_and_positive_skill_evidence_only():
    resume = SimpleNamespace(id=uuid4(), original_filename="cv.txt", extraction_status="completed", storage_uri="fixture.txt")
    extraction = SimpleNamespace(
        resume=resume,
        extracted_data={
            "fields": {"DESIGNATION": ["Backend Engineer"], "DEGREE": ["BSc IT"], "EXPERIENCE": ["4 years"]},
            "skills": [
                {"skill_id": "python", "canonical_name": "Python", "positive_claim": True, "status": "experienced"},
                {"skill_id": "sql", "canonical_name": "SQL", "positive_claim": False, "status": "aspirational"},
            ],
            "entities": [{"label": "DESIGNATION", "text": "Backend Engineer"}],
        },
    )
    details = candidate_details(SimpleNamespace(display_name="Fictional Candidate"), resume, extraction)
    assert details["name"] == "Fictional Candidate"
    assert details["professional_title"] == "Backend Engineer"
    assert details["skills"] == ["Python"]
    assert details["skill_ids"] == ["python"]
    assert details["resume_available"] is False


def test_screening_summary_keeps_missing_profile_and_extraction_values_unavailable():
    details = candidate_details(None, None, None)
    assert details["name"] is None
    assert details["professional_title"] is None
    assert details["skills"] == []
    assert details["resume_available"] is False
