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
def test_anomaly_api_persistence_and_authorization(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    if not os.getenv("DATABASE_URL"):
        pytest.skip("DATABASE_URL is not configured")
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "resume_storage_root", str(tmp_path))
    suffix = uuid.uuid4().hex
    password = "Phase12HPassword123"
    candidate_email = f"h-candidate-{suffix}@example.com"
    employer_email = f"h-employer-{suffix}@example.com"
    candidate = call("POST", "/api/v1/auth/register", json={"email": candidate_email, "password": password, "role": "candidate", "display_name": "Fictional Candidate"})
    employer = call("POST", "/api/v1/auth/register", json={"email": employer_email, "password": password, "role": "employer", "organization_name": "Fictional Employer"})
    assert candidate.status_code == 201 and employer.status_code == 201
    ct = call("POST", "/api/v1/auth/login", json={"email": candidate_email, "password": password}).json()["access_token"]
    et = call("POST", "/api/v1/auth/login", json={"email": employer_email, "password": password}).json()["access_token"]
    ch, eh = {"Authorization": f"Bearer {ct}"}, {"Authorization": f"Bearer {et}"}
    resume = call("POST", "/api/v1/resumes/upload", headers=ch, files={"file": ("fictional.txt", b"Fictional Engineer\nFictional Company\n2020 - 2024\n4 years of experience", "text/plain")})
    assert resume.status_code == 201
    resume_id = resume.json()["id"]
    assert call("POST", f"/api/v1/resumes/{resume_id}/extract", headers=ch).status_code == 200
    analysis = call("POST", f"/api/v1/resumes/{resume_id}/anomalies/analyze", headers=ch)
    assert analysis.status_code == 201, analysis.text
    assert analysis.json()["review_status"] == "review_required"
    analysis_id = analysis.json()["id"]
    assert call("GET", f"/api/v1/anomalies/{analysis_id}", headers=ch).status_code == 200
    assert call("GET", f"/api/v1/anomalies/{analysis_id}", headers=eh).status_code == 403
    assert call("GET", f"/api/v1/resumes/{resume_id}/anomalies", headers=ch).json()["total"] == 1
