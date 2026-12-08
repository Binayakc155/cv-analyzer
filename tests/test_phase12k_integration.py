import os
import uuid
import asyncio

import httpx

import pytest


def call(method: str, path: str, **kwargs) -> httpx.Response:
    async def run() -> httpx.Response:
        transport = httpx.ASGITransport(app=__import__("app.main", fromlist=["app"]).app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.request(method, path, **kwargs)
    return asyncio.run(run())


@pytest.mark.integration
def test_dashboard_and_report_role_scope():
    if not os.getenv("DATABASE_URL"):
        pytest.skip("DATABASE_URL is not configured")
    suffix = uuid.uuid4().hex
    password = "Phase12KPassword123"
    email = f"k-candidate-{suffix}@example.com"
    registered = call("POST", "/api/v1/auth/register", json={"email": email, "password": password, "role": "candidate", "display_name": "Fictional Dashboard Candidate"})
    assert registered.status_code == 201, registered.text
    token = call("POST", "/api/v1/auth/login", json={"email": email, "password": password}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    dashboard = call("GET", "/api/v1/dashboard/candidate", headers=headers)
    assert dashboard.status_code == 200 and dashboard.json()["scope"] == "candidate"
    report = call("POST", "/api/v1/reports/generate", headers=headers, json={"report_type": "candidate_dashboard", "format": "json"})
    assert report.status_code == 201, report.text
    report_id = report.json()["id"]
    download = call("GET", f"/api/v1/reports/{report_id}/download", headers=headers)
    assert download.status_code == 200 and download.headers["content-type"].startswith("application/json")
    assert call("GET", "/api/v1/dashboard/employer", headers=headers).status_code == 403
