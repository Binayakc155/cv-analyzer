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
def test_skill_gap_confirmation_roadmap_persistence_and_privacy(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    if not os.getenv("DATABASE_URL"):
        pytest.skip("DATABASE_URL is not configured")
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "resume_storage_root", str(tmp_path))
    suffix = uuid.uuid4().hex
    password = "Phase12JPassword123"
    candidate_email = f"j-candidate-{suffix}@example.com"
    employer_email = f"j-employer-{suffix}@example.com"
    assert call("POST", "/api/v1/auth/register", json={"email": candidate_email, "password": password, "role": "candidate", "display_name": "Fictional Candidate"}).status_code == 201
    assert call("POST", "/api/v1/auth/register", json={"email": employer_email, "password": password, "role": "employer", "organization_name": "Fictional Employer"}).status_code == 201
    ct = call("POST", "/api/v1/auth/login", json={"email": candidate_email, "password": password}).json()["access_token"]
    et = call("POST", "/api/v1/auth/login", json={"email": employer_email, "password": password}).json()["access_token"]
    ch, eh = {"Authorization": f"Bearer {ct}"}, {"Authorization": f"Bearer {et}"}
    job = call("POST", "/api/v1/jobs", headers=eh, json={"title": "Fictional Python API Role", "description": "Python is mandatory. FastAPI is preferred.", "status": "published"}).json()
    resume = call("POST", "/api/v1/resumes/upload", headers=ch, files={"file": ("fictional.txt", b"Experienced Python developer. Learning FastAPI.", "text/plain")}).json()
    resume_id = resume["id"]
    assert call("POST", f"/api/v1/resumes/{resume_id}/extract", headers=ch).status_code == 200
    analysis = call("POST", "/api/v1/skill-gaps/analyze", headers=ch, json={"resume_id": resume_id, "job_id": job["id"]})
    assert analysis.status_code == 201, analysis.text
    analysis_body = analysis.json()
    assert analysis_body["output"]["model_prediction"]["qualified"] is False
    skills = analysis_body["output"]["model_prediction"]["skills"]
    if skills:
        skill = skills[0]
        confirmation = call("PATCH", f"/api/v1/skill-gaps/{analysis_body['id']}/confirmations", headers=ch, json={"confirmations": [{"skill_key": skill["skill_id"], "decision": "confirm_learning_need"}]})
        assert confirmation.status_code == 200, confirmation.text
    roadmap = call("POST", f"/api/v1/skill-gaps/{analysis_body['id']}/roadmap", headers=ch)
    assert roadmap.status_code == 201, roadmap.text
    roadmap_body = roadmap.json()
    assert roadmap_body["output"]["prototype_only"] is True
    assert call("GET", "/api/v1/learning-roadmaps", headers=eh).status_code == 403
    items = roadmap_body["output"].get("learning_sequence", [])
    if items:
        progress = call("PATCH", f"/api/v1/learning-roadmaps/{roadmap_body['id']}/items/{items[0]['item_id']}", headers=ch, json={"status": "in_progress"})
        assert progress.status_code == 200
        assert progress.json()["output"]["learning_sequence"][0]["progress_status"] == "in_progress"
