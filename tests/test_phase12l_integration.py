import asyncio
import os
import uuid

import httpx
import pytest

from app.core.security import hash_password
from app.database.session import SessionLocal
from app.main import app
from app.models import User


def call(method: str, path: str, **kwargs) -> httpx.Response:
    async def run() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(run())


@pytest.mark.integration
def test_phase12l_candidate_employer_admin_workflows():
    if not os.getenv("DATABASE_URL"):
        pytest.skip("DATABASE_URL is not configured")
    suffix = uuid.uuid4().hex
    password = "Phase12LWorkflow123"
    candidate_email = f"l-candidate-{suffix}@example.com"
    employer_email = f"l-employer-{suffix}@example.com"
    admin_email = f"l-admin-{suffix}@example.com"

    candidate = call("POST", "/api/v1/auth/register", json={"email": candidate_email, "password": password, "role": "candidate", "display_name": "Fictional L Candidate"})
    employer = call("POST", "/api/v1/auth/register", json={"email": employer_email, "password": password, "role": "employer", "organization_name": "Fictional L Employer"})
    assert candidate.status_code == 201 and employer.status_code == 201
    with SessionLocal() as session:
        administrator = User(email=admin_email, password_hash=hash_password(password), role="administrator", status="active")
        session.add(administrator)
        session.commit()

    candidate_token = call("POST", "/api/v1/auth/login", json={"email": candidate_email, "password": password}).json()["access_token"]
    employer_token = call("POST", "/api/v1/auth/login", json={"email": employer_email, "password": password}).json()["access_token"]
    admin_token = call("POST", "/api/v1/auth/login", json={"email": admin_email, "password": password}).json()["access_token"]
    ch = {"Authorization": f"Bearer {candidate_token}"}
    eh = {"Authorization": f"Bearer {employer_token}"}
    ah = {"Authorization": f"Bearer {admin_token}"}

    assert call("PATCH", "/api/v1/users/me", headers=ch, json={"display_name": "Fictional L Candidate Updated", "location": "Fictional City"}).status_code == 200
    job_response = call("POST", "/api/v1/jobs", headers=eh, json={"title": "Fictional Offline API Role", "description": "Python SQL and FastAPI are required. Docker is preferred.", "status": "draft"})
    assert job_response.status_code == 201, job_response.text
    job_id = job_response.json()["id"]
    assert call("POST", f"/api/v1/jobs/{job_id}/skills/extract", headers=eh).status_code == 200
    assert call("PATCH", f"/api/v1/jobs/{job_id}", headers=eh, json={"status": "published"}).status_code == 200
    assert any(row["id"] == job_id for row in call("GET", "/api/v1/jobs", headers=ch).json())

    resume_text = b"Fictional Candidate\nfictional.candidate@example.invalid\n+1 555 010 2020\nPython SQL FastAPI Docker\nExample Labs, 2021-2024"
    upload = call("POST", "/api/v1/resumes/upload", headers=ch, files={"file": ("fictional-phase12l.txt", resume_text, "text/plain")})
    assert upload.status_code == 201, upload.text
    resume_id = upload.json()["id"]
    extraction = call("POST", f"/api/v1/resumes/{resume_id}/extract", headers=ch)
    assert extraction.status_code == 200 and extraction.json()["review_required"] is True
    assert call("POST", f"/api/v1/resumes/{resume_id}/skills/extract", headers=ch).status_code == 200

    matching = call("POST", "/api/v1/matching/analyze", headers=ch, json={"resume_id": resume_id, "job_id": job_id, "mode": "hybrid"})
    assert matching.status_code == 201, matching.text
    match_id = matching.json()["id"]
    score = call("POST", f"/api/v1/matching/{match_id}/score", headers=ch)
    assert score.status_code == 200 and score.json()["human_review_status"] == "pending"
    recommendations = call("POST", f"/api/v1/resumes/{resume_id}/recommendations/generate", headers=ch, json={"top_k": 5})
    assert recommendations.status_code == 201, recommendations.text
    anomaly = call("POST", f"/api/v1/resumes/{resume_id}/anomalies/analyze", headers=ch)
    assert anomaly.status_code == 201 and anomaly.json()["review_status"] == "review_required"
    gap = call("POST", "/api/v1/skill-gaps/analyze", headers=ch, json={"resume_id": resume_id, "job_id": job_id})
    assert gap.status_code == 201, gap.text
    gap_body = gap.json()
    prediction_skills = gap_body["output"]["model_prediction"].get("skills", [])
    if prediction_skills:
        assert call("PATCH", f"/api/v1/skill-gaps/{gap_body['id']}/confirmations", headers=ch, json={"confirmations": [{"skill_key": prediction_skills[0]["skill_id"], "decision": "confirm_learning_need"}]}).status_code == 200
    roadmap = call("POST", f"/api/v1/skill-gaps/{gap_body['id']}/roadmap", headers=ch)
    assert roadmap.status_code == 201, roadmap.text
    roadmap_body = roadmap.json()
    items = roadmap_body["output"].get("learning_sequence", [])
    if items:
        assert call("PATCH", f"/api/v1/learning-roadmaps/{roadmap_body['id']}/items/{items[0]['item_id']}", headers=ch, json={"status": "in_progress"}).status_code == 200

    application = call("POST", "/api/v1/applications", headers=ch, json={"job_id": job_id, "resume_id": resume_id})
    assert application.status_code == 201, application.text
    application_id = application.json()["id"]
    assert call("GET", f"/api/v1/jobs/{job_id}/applications", headers=eh).status_code == 200
    shortlisted = call("POST", f"/api/v1/applications/{application_id}/shortlist", headers=eh)
    assert shortlisted.status_code == 200 and shortlisted.json()["human_review_status"] == "shortlisted"
    assert call("POST", f"/api/v1/applications/{application_id}/shortlist", headers=ch).status_code == 403
    assert call("POST", f"/api/v1/matching/{match_id}/score", headers=eh).status_code == 200
    ranking = call("POST", f"/api/v1/jobs/{job_id}/rankings", headers=eh, json={"top_k": 10})
    assert ranking.status_code == 201, ranking.text
    ranking_results = call("GET", f"/api/v1/rankings/{ranking.json()['id']}/results", headers=eh)
    assert ranking_results.status_code == 200
    statuses = {row["output"].get("status") for row in ranking_results.json()}
    assert statuses <= {"experimental_ranked", "evidence_review", "not_reranked", "withdrawn"}

    assert call("GET", "/api/v1/dashboard/candidate", headers=ch).status_code == 200
    assert call("GET", "/api/v1/dashboard/employer", headers=eh).status_code == 200
    assert call("GET", "/api/v1/dashboard/admin", headers=ah).status_code == 200
    candidate_report_ids = []
    for fmt in ("json", "pdf", "csv"):
        report = call("POST", "/api/v1/reports/generate", headers=ch, json={"report_type": "candidate_dashboard", "format": fmt})
        assert report.status_code == 201, report.text
        candidate_report_ids.append(report.json()["id"])
        assert call("GET", f"/api/v1/reports/{report.json()['id']}/download", headers=ch).status_code == 200
    ranking_report = call("POST", "/api/v1/reports/generate", headers=eh, json={"report_type": "candidate_ranking", "format": "json", "job_id": job_id})
    analytics_report = call("POST", "/api/v1/reports/generate", headers=eh, json={"report_type": "employer_analytics", "format": "json"})
    assert ranking_report.status_code == 201 and analytics_report.status_code == 201
    assert call("GET", f"/api/v1/reports/{candidate_report_ids[0]}", headers=ah).status_code == 404
    admin_report = call("POST", "/api/v1/reports/generate", headers=ah, json={"report_type": "admin_health", "format": "json"})
    assert admin_report.status_code == 201 and call("GET", f"/api/v1/reports/{admin_report.json()['id']}/download", headers=ah).status_code == 200
    assert call("GET", f"/api/v1/resumes/{resume_id}", headers=ah).status_code == 403

    assert call("PATCH", f"/api/v1/jobs/{job_id}", headers=eh, json={"status": "closed"}).status_code == 200
    assert call("POST", f"/api/v1/applications/{application_id}/withdraw", headers=ch).status_code == 200
    assert call("GET", f"/api/v1/matching/{match_id}/score", headers=eh).status_code == 404
    assert call("GET", f"/api/v1/reports/{ranking_report.json()['id']}/download", headers=eh).status_code == 409

    assert call("PATCH", f"/api/v1/admin/users/{candidate.json()['id']}/status", headers=ah, json={"status": "disabled"}).status_code == 200
    assert call("GET", "/api/v1/auth/me", headers=ch).status_code == 401
