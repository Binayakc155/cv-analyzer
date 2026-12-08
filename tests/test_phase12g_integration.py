import asyncio
import os
import uuid

import httpx
import pytest

from app.main import app


def call(method: str, path: str, **kwargs) -> httpx.Response:
    async def run() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.request(method, path, **kwargs)
    return asyncio.run(run())


@pytest.mark.integration
def test_application_scoring_ranking_and_withdrawal(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    if not os.getenv("DATABASE_URL"):
        pytest.skip("DATABASE_URL is not configured")
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "resume_storage_root", str(tmp_path))
    suffix = uuid.uuid4().hex
    password = "Phase12GPassword123"
    c_email = f"g-candidate-{suffix}@example.com"
    e_email = f"g-employer-{suffix}@example.com"
    assert call("POST", "/api/v1/auth/register", json={"email": c_email, "password": password, "role": "candidate", "display_name": "Fictional Candidate"}).status_code == 201
    assert call("POST", "/api/v1/auth/register", json={"email": e_email, "password": password, "role": "employer", "organization_name": "Fictional Employer"}).status_code == 201
    c_token = call("POST", "/api/v1/auth/login", json={"email": c_email, "password": password}).json()["access_token"]
    e_token = call("POST", "/api/v1/auth/login", json={"email": e_email, "password": password}).json()["access_token"]
    ch = {"Authorization": f"Bearer {c_token}"}
    eh = {"Authorization": f"Bearer {e_token}"}
    job = call("POST", "/api/v1/jobs", headers=eh, json={"title": "Fictional Python Role", "description": "Python is required.", "status": "published"}).json()
    resume = call("POST", "/api/v1/resumes/upload", headers=ch, files={"file": ("g.txt", b"Experienced Python developer.", "text/plain")}).json()
    resume_id = resume["id"]
    assert call("POST", f"/api/v1/resumes/{resume_id}/extract", headers=ch).status_code == 200
    application = call("POST", "/api/v1/applications", headers=ch, json={"job_id": job["id"], "resume_id": resume_id})
    assert application.status_code == 201, application.text
    application_id = application.json()["id"]
    assert call("POST", "/api/v1/applications", headers=ch, json={"job_id": job["id"], "resume_id": resume_id}).status_code == 409
    assert call("GET", f"/api/v1/jobs/{job['id']}/applications", headers=eh).status_code == 200
    match = call("POST", "/api/v1/matching/analyze", headers=ch, json={"resume_id": resume_id, "job_id": job["id"]})
    assert match.status_code == 201, match.text
    match_id = match.json()["id"]
    score = call("POST", f"/api/v1/matching/{match_id}/score", headers=ch)
    assert score.status_code == 200, score.text
    assert score.json()["output"]["available_weight"] > 0
    assert call("POST", f"/api/v1/matching/{match_id}/score", headers=eh).status_code == 200
    ranking = call("POST", f"/api/v1/jobs/{job['id']}/rankings", headers=eh, json={"top_k": 1})
    assert ranking.status_code == 201, ranking.text
    run_id = ranking.json()["id"]
    results = call("GET", f"/api/v1/rankings/{run_id}/results", headers=eh)
    assert results.status_code == 200 and len(results.json()) == 1
    assert call("GET", f"/api/v1/rankings/{run_id}/results", headers=ch).status_code == 403
    withdrawn = call("POST", f"/api/v1/applications/{application_id}/withdraw", headers=ch)
    assert withdrawn.status_code == 200 and withdrawn.json()["status"] == "withdrawn"
    after = call("GET", f"/api/v1/rankings/{run_id}/results", headers=eh).json()
    assert after[0]["output"]["status"] == "withdrawn"
