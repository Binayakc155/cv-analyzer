import asyncio
import os
import uuid

import httpx
import pytest

from app.main import app
from app.services.skill_service import analyze_text


def call(method: str, path: str, **kwargs) -> httpx.Response:
    async def run() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.request(method, path, **kwargs)
    return asyncio.run(run())


def test_context_and_possession_examples_are_distinguished() -> None:
    experienced = analyze_text("Experienced Python developer.", mode="fast", document_type="resume")
    aspirational = analyze_text("Planning to learn Python.", mode="fast", document_type="resume")
    negated = analyze_text("No experience with Python.", mode="fast", document_type="resume")
    assert experienced["skills"][0]["positive_claim"] is True
    assert aspirational["skills"][0]["positive_claim"] is False
    assert aspirational["skills"][0]["status"] == "aspirational"
    assert negated["skills"][0]["positive_claim"] is False
    assert negated["skills"][0]["status"] == "negated"


@pytest.mark.integration
def test_taxonomy_jobs_requirements_matching_and_authorization(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    if not os.getenv("DATABASE_URL"):
        pytest.skip("DATABASE_URL is not configured")
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "resume_storage_root", str(tmp_path))
    suffix = uuid.uuid4().hex
    password = "Phase12FPassword123"
    candidate_email = f"phase12f-candidate-{suffix}@example.com"
    employer_email = f"phase12f-employer-{suffix}@example.com"
    candidate = call("POST", "/api/v1/auth/register", json={"email": candidate_email, "password": password, "role": "candidate", "display_name": "Fictional Candidate"})
    employer = call("POST", "/api/v1/auth/register", json={"email": employer_email, "password": password, "role": "employer", "organization_name": "Fictional Labs"})
    assert candidate.status_code == 201 and employer.status_code == 201
    candidate_token = call("POST", "/api/v1/auth/login", json={"email": candidate_email, "password": password}).json()["access_token"]
    employer_token = call("POST", "/api/v1/auth/login", json={"email": employer_email, "password": password}).json()["access_token"]
    candidate_headers = {"Authorization": f"Bearer {candidate_token}"}
    employer_headers = {"Authorization": f"Bearer {employer_token}"}

    skills = call("GET", "/api/v1/skills", headers=candidate_headers, params={"q": "Python"})
    assert skills.status_code == 200 and skills.json()["total"] >= 1
    job = call("POST", "/api/v1/jobs", headers=employer_headers, json={"title": "Fictional Python Engineer", "description": "Python is required. SQL is preferred. Java is not required.", "status": "draft"})
    assert job.status_code == 201
    job_id = job.json()["id"]
    assert call("GET", f"/api/v1/jobs/{job_id}", headers=candidate_headers).status_code == 404
    assert call("POST", f"/api/v1/jobs/{job_id}/skills/extract", headers=employer_headers).status_code == 200
    published = call("PATCH", f"/api/v1/jobs/{job_id}", headers=employer_headers, json={"status": "published"})
    assert published.status_code == 200
    requirements = call("GET", f"/api/v1/jobs/{job_id}/skills", headers=candidate_headers)
    assert requirements.status_code == 200

    content = b"Experienced Python developer. Email: candidate@example.com. SQL experience."
    upload = call("POST", "/api/v1/resumes/upload", headers=candidate_headers, files={"file": ("fictional.txt", content, "text/plain")})
    assert upload.status_code == 201
    resume_id = upload.json()["id"]
    assert call("POST", f"/api/v1/resumes/{resume_id}/extract", headers=candidate_headers).status_code == 200
    extracted_skills = call("POST", f"/api/v1/resumes/{resume_id}/skills/extract", headers=candidate_headers)
    assert extracted_skills.status_code == 200
    assert any(row["positive_claim"] for row in extracted_skills.json()["result"]["skills"])
    assert call("POST", "/api/v1/matching/analyze", headers=employer_headers, json={"resume_id": resume_id, "job_id": job_id}).status_code == 403
    match = call("POST", "/api/v1/matching/analyze", headers=candidate_headers, json={"resume_id": resume_id, "job_id": job_id})
    assert match.status_code == 201, match.text
    match_body = match.json()
    assert match_body["human_review_status"] == "pending"
    assert match_body["output"]["model_disagreement"] in (True, False)
    assert match_body["output"]["semantic_similarity"] is not None
    match_id = match_body["id"]
    assert call("GET", f"/api/v1/matching/{match_id}", headers=candidate_headers).status_code == 200
    updated = call("PATCH", f"/api/v1/jobs/{job_id}", headers=employer_headers, json={"description": "Python is required."})
    assert updated.status_code == 200
    assert call("GET", f"/api/v1/matching/{match_id}", headers=candidate_headers).json()["human_review_status"] == "stale"
    assert call("DELETE", f"/api/v1/resumes/{resume_id}", headers=candidate_headers).status_code == 204
    assert call("DELETE", f"/api/v1/jobs/{job_id}", headers=employer_headers).status_code == 204
