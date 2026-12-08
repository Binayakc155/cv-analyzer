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
def test_recommendation_api_persistence_filters_and_ownership(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    if not os.getenv("DATABASE_URL"):
        pytest.skip("DATABASE_URL is not configured")
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "resume_storage_root", str(tmp_path))
    suffix = uuid.uuid4().hex
    password = "Phase12IPassword123"
    candidate_email = f"i-candidate-{suffix}@example.com"
    employer_email = f"i-employer-{suffix}@example.com"
    assert call("POST", "/api/v1/auth/register", json={"email": candidate_email, "password": password, "role": "candidate", "display_name": "Fictional Candidate"}).status_code == 201
    assert call("POST", "/api/v1/auth/register", json={"email": employer_email, "password": password, "role": "employer", "organization_name": "Fictional Employer"}).status_code == 201
    ct = call("POST", "/api/v1/auth/login", json={"email": candidate_email, "password": password}).json()["access_token"]
    et = call("POST", "/api/v1/auth/login", json={"email": employer_email, "password": password}).json()["access_token"]
    ch, eh = {"Authorization": f"Bearer {ct}"}, {"Authorization": f"Bearer {et}"}
    job = call("POST", "/api/v1/jobs", headers=eh, json={"title": "Fictional Python Engineer", "description": "Python FastAPI SQL required.", "location": "Remote", "employment_type": "full-time", "status": "published"}).json()
    resume = call("POST", "/api/v1/resumes/upload", headers=ch, files={"file": ("fictional.txt", b"Fictional Python FastAPI developer with SQL.", "text/plain")}).json()
    resume_id = resume["id"]
    assert call("POST", f"/api/v1/resumes/{resume_id}/extract", headers=ch).status_code == 200
    generated = call("POST", f"/api/v1/resumes/{resume_id}/recommendations/generate", headers=ch, json={"top_k": 5, "location": "Remote", "employment_type": "full-time"})
    assert generated.status_code == 201, generated.text
    body = generated.json()
    assert body["total"] == 1 and body["items"][0]["job_id"] == job["id"]
    recommendation_id = body["items"][0]["id"]
    assert call("GET", f"/api/v1/recommendations/{recommendation_id}", headers=ch).status_code == 200
    assert call("GET", f"/api/v1/resumes/{resume_id}/recommendations", headers=eh).status_code == 403
    assert call("PATCH", f"/api/v1/jobs/{job['id']}", headers=eh, json={"status": "closed"}).status_code == 200
    assert call("GET", f"/api/v1/recommendations/{recommendation_id}", headers=ch).status_code == 404
