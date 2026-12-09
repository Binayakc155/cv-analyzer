from __future__ import annotations

import asyncio
import os
import uuid

import httpx
import pytest
from sqlalchemy import delete, func, select

from app.core.security import hash_password
from app.database.session import SessionLocal
from app.main import app
from app.models import Report, User
from app.storage.report_storage import delete_report


def call(method: str, path: str, **kwargs) -> httpx.Response:
    async def run() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(run())


@pytest.mark.integration
def test_phase13g_dashboard_report_formats_and_authorization():
    if not os.getenv("DATABASE_URL"):
        pytest.skip("DATABASE_URL is not configured")

    suffix = uuid.uuid4().hex
    password = "Phase13GDashboard123"
    candidate_email = f"g-candidate-{suffix}@example.com"
    employer_email = f"g-employer-{suffix}@example.com"
    admin_email = f"g-admin-{suffix}@example.com"
    fixture_emails = {candidate_email, employer_email, admin_email}
    report_ids: list[str] = []

    try:
        candidate = call("POST", "/api/v1/auth/register", json={"email": candidate_email, "password": password, "role": "candidate", "display_name": "Fictional G Candidate"})
        employer = call("POST", "/api/v1/auth/register", json={"email": employer_email, "password": password, "role": "employer", "organization_name": "Fictional G Employer"})
        assert candidate.status_code == 201 and employer.status_code == 201
        with SessionLocal() as session:
            session.add(User(email=admin_email, password_hash=hash_password(password), role="administrator", status="active"))
            session.commit()

        candidate_token = call("POST", "/api/v1/auth/login", json={"email": candidate_email, "password": password}).json()["access_token"]
        employer_token = call("POST", "/api/v1/auth/login", json={"email": employer_email, "password": password}).json()["access_token"]
        admin_token = call("POST", "/api/v1/auth/login", json={"email": admin_email, "password": password}).json()["access_token"]
        candidate_headers = {"Authorization": f"Bearer {candidate_token}"}
        employer_headers = {"Authorization": f"Bearer {employer_token}"}
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        candidate_dashboard = call("GET", "/api/v1/dashboard/candidate", headers=candidate_headers)
        assert candidate_dashboard.status_code == 200
        candidate_body = candidate_dashboard.json()
        assert candidate_body["resume_summary"]["count"] == 0
        assert candidate_body["skills"]["canonical_count"] == 0
        assert candidate_body["data_quality"]["historical_trends_inferred"] is False
        assert call("GET", "/api/v1/dashboard/candidate?start=2026-01-01T00:00:00Z&end=2026-12-31T23:59:59Z", headers=candidate_headers).json()["filters"]["start"].startswith("2026-01-01")

        employer_dashboard = call("GET", "/api/v1/dashboard/employer", headers=employer_headers)
        assert employer_dashboard.status_code == 200
        employer_body = employer_dashboard.json()
        assert employer_body["jobs"]["total"] == 0
        assert employer_body["applications"]["total"] == 0
        assert employer_body["data_quality"]["private_candidate_content_excluded"] is True

        with SessionLocal() as session:
            expected_candidate_users = session.scalar(select(func.count()).select_from(User).where(User.role == "candidate"))
        admin_dashboard = call("GET", "/api/v1/dashboard/admin", headers=admin_headers)
        assert admin_dashboard.status_code == 200
        assert admin_dashboard.json()["users"]["by_role"]["candidate"] == expected_candidate_users
        assert admin_dashboard.json()["data_quality"]["private_report_content_excluded"] is True

        for fmt, expected_type in (("json", "application/json"), ("pdf", "application/pdf"), ("csv", "text/csv")):
            report = call("POST", "/api/v1/reports/generate", headers=candidate_headers, json={"report_type": "candidate_dashboard", "format": fmt})
            assert report.status_code == 201, report.text
            report_id = report.json()["id"]
            report_ids.append(report_id)
            downloaded = call("GET", f"/api/v1/reports/{report_id}/download", headers=candidate_headers)
            assert downloaded.status_code == 200
            assert downloaded.headers["content-type"].startswith(expected_type)
            if fmt == "json":
                assert downloaded.json()["_report_metadata"]["brand"] == "CV Analyzer"
            if fmt == "csv":
                assert b"field,value" in downloaded.content

        assert call("GET", f"/api/v1/reports/{report_ids[0]}", headers=employer_headers).status_code == 404
        assert call("GET", f"/api/v1/reports/{report_ids[0]}", headers=admin_headers).status_code == 404
        admin_report = call("POST", "/api/v1/reports/generate", headers=admin_headers, json={"report_type": "admin_health", "format": "json"})
        assert admin_report.status_code == 201
        assert call("GET", f"/api/v1/reports/{admin_report.json()['id']}", headers=admin_headers).status_code == 200
        assert call("GET", f"/api/v1/reports/{admin_report.json()['id']}", headers=candidate_headers).status_code == 404
        assert call("DELETE", f"/api/v1/reports/{report_ids[0]}", headers=candidate_headers).status_code == 204
        assert call("GET", f"/api/v1/reports/{report_ids[0]}", headers=candidate_headers).status_code == 404
    finally:
        with SessionLocal() as session:
            users = list(session.scalars(select(User).where(User.email.in_(fixture_emails))).all())
            user_ids = [user.id for user in users]
            reports = list(session.scalars(select(Report).where(Report.owner_user_id.in_(user_ids))).all()) if user_ids else []
            for report in reports:
                delete_report(report.storage_uri)
            session.execute(delete(User).where(User.id.in_(user_ids)))
            session.commit()
