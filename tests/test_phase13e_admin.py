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
def test_phase13e_administrator_operations_and_boundaries() -> None:
    if not os.getenv("DATABASE_URL"):
        pytest.skip("DATABASE_URL is not configured")
    suffix = uuid.uuid4().hex
    password = "Phase13EAdminPassword123"
    candidate_email = f"phase13e-candidate-{suffix}@example.com"
    employer_email = f"phase13e-employer-{suffix}@example.com"
    admin_email = f"phase13e-admin-{suffix}@example.com"
    candidate = call("POST", "/api/v1/auth/register", json={"email": candidate_email, "password": password, "role": "candidate", "display_name": "Fictional Candidate"})
    employer = call("POST", "/api/v1/auth/register", json={"email": employer_email, "password": password, "role": "employer", "organization_name": "Fictional Employer"})
    assert candidate.status_code == 201 and employer.status_code == 201
    with SessionLocal() as session:
        administrator = User(email=admin_email, password_hash=hash_password(password), role="administrator", status="active")
        session.add(administrator)
        session.flush()
        admin_id = str(administrator.id)
        session.commit()
    candidate_token = call("POST", "/api/v1/auth/login", json={"email": candidate_email, "password": password}).json()["access_token"]
    employer_token = call("POST", "/api/v1/auth/login", json={"email": employer_email, "password": password}).json()["access_token"]
    admin_token = call("POST", "/api/v1/auth/login", json={"email": admin_email, "password": password}).json()["access_token"]
    ch = {"Authorization": f"Bearer {candidate_token}"}
    eh = {"Authorization": f"Bearer {employer_token}"}
    ah = {"Authorization": f"Bearer {admin_token}"}
    assert call("GET", "/api/v1/dashboard/admin", headers=ch).status_code == 403
    assert call("GET", "/api/v1/admin/models", headers=eh).status_code == 403
    dashboard = call("GET", "/api/v1/dashboard/admin", headers=ah)
    assert dashboard.status_code == 200
    assert "password_hash" not in dashboard.text and "access_token" not in dashboard.text
    assert call("GET", "/api/v1/admin/users?role=candidate&limit=10", headers=ah).status_code == 200
    assert call("GET", "/api/v1/admin/system-health", headers=ah).status_code == 200
    models = call("GET", "/api/v1/admin/models", headers=ah)
    model_payload = models.json()
    assert models.status_code == 200 and "password" not in models.text.lower()
    assert model_payload["skill_gap_qualified"] is False
    assert model_payload["evaluation_dataset_type"] == "fictional_short_text_runtime_examples"
    assert model_payload["real_world_performance"] == "unverified"
    assert model_payload["component_evidence"] and all("path" not in item for item in model_payload["component_evidence"])
    assert call("GET", "/api/v1/admin/audit-logs?limit=10", headers=ah).status_code == 200
    target_id = employer.json()["id"]
    assert call("PATCH", f"/api/v1/admin/users/{target_id}/status", headers=ah, json={"status": "disabled"}).status_code == 200
    assert call("POST", "/api/v1/auth/login", json={"email": employer_email, "password": password}).status_code == 401
    assert call("PATCH", f"/api/v1/admin/users/{target_id}/status", headers=ah, json={"status": "active"}).status_code == 200
    assert call("POST", "/api/v1/auth/login", json={"email": employer_email, "password": password}).status_code == 200
    assert call("PATCH", f"/api/v1/admin/users/{admin_id}/status", headers=ah, json={"status": "disabled"}).status_code == 400
