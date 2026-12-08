import asyncio
import os
import uuid

import httpx
import jwt
import pytest
from sqlalchemy import select

from app.core.security import hash_password
from app.database.session import SessionLocal
from app.main import app
from app.models import User


pytestmark = pytest.mark.skipif(not os.getenv("DATABASE_URL"), reason="DATABASE_URL is not configured")


def call(method: str, path: str, **kwargs):
    async def request():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.request(method, path, **kwargs)
    return asyncio.run(request())


def test_authentication_authorization_and_sessions() -> None:
    suffix = uuid.uuid4().hex
    candidate_email = f"candidate-{suffix}@example.com"
    employer_email = f"employer-{suffix}@example.com"
    password = "CandidatePassword123"
    new_password = "NewCandidatePassword456"

    candidate = call("POST", "/api/v1/auth/register", json={"email": candidate_email, "password": password, "role": "candidate", "display_name": "Candidate"})
    employer = call("POST", "/api/v1/auth/register", json={"email": employer_email, "password": password, "role": "employer", "organization_name": "Employer"})
    assert candidate.status_code == 201 and employer.status_code == 201
    assert "password_hash" not in candidate.text
    assert call("POST", "/api/v1/auth/register", json={"email": candidate_email, "password": password}).status_code == 409
    assert call("POST", "/api/v1/auth/register", json={"email": f"bad-{suffix}@example.com", "password": "weak"}).status_code == 422

    assert call("POST", "/api/v1/auth/login", json={"email": candidate_email, "password": "wrong-password"}).status_code == 401
    login = call("POST", "/api/v1/auth/login", json={"email": candidate_email, "password": password})
    assert login.status_code == 200
    tokens = login.json()
    access = tokens["access_token"]
    refresh = tokens["refresh_token"]
    headers = {"Authorization": f"Bearer {access}"}
    assert call("GET", "/api/v1/auth/me", headers=headers).status_code == 200
    assert call("GET", "/api/v1/users/me", headers=headers).status_code == 200
    assert call("PATCH", "/api/v1/users/me", headers=headers, json={"role": "administrator"}).status_code == 422
    assert call("GET", "/api/v1/admin/users", headers=headers).status_code == 403

    rotated = call("POST", "/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert rotated.status_code == 200
    assert call("POST", "/api/v1/auth/refresh", json={"refresh_token": refresh}).status_code == 401
    new_tokens = rotated.json()
    assert call("POST", "/api/v1/auth/logout", json={"refresh_token": new_tokens["refresh_token"]}).status_code == 204
    assert call("POST", "/api/v1/auth/refresh", json={"refresh_token": new_tokens["refresh_token"]}).status_code == 401

    login2 = call("POST", "/api/v1/auth/login", json={"email": candidate_email, "password": password}).json()
    headers2 = {"Authorization": f"Bearer {login2['access_token']}"}
    assert call("POST", "/api/v1/auth/change-password", headers=headers2, json={"current_password": password, "new_password": new_password}).status_code == 204
    assert call("GET", "/api/v1/auth/me", headers=headers2).status_code == 200
    assert call("POST", "/api/v1/auth/login", json={"email": candidate_email, "password": new_password}).status_code == 200

    assert SessionLocal is not None
    with SessionLocal.begin() as session:
        admin_email = f"admin-{suffix}@example.com"
        admin = User(email=admin_email, password_hash=hash_password("AdminPassword123"), role="administrator", status="active")
        session.add(admin)
        session.flush()
        admin_id = admin.id
    admin_login = call("POST", "/api/v1/auth/login", json={"email": admin_email, "password": "AdminPassword123"}).json()
    admin_headers = {"Authorization": f"Bearer {admin_login['access_token']}"}
    assert call("GET", "/api/v1/admin/users", headers=admin_headers).status_code == 200
    target_id = employer.json()["id"]
    assert call("PATCH", f"/api/v1/admin/users/{target_id}/status", headers=admin_headers, json={"status": "disabled"}).status_code == 200
    assert call("POST", "/api/v1/auth/login", json={"email": employer_email, "password": password}).status_code == 401

    expired = jwt.encode({"sub": candidate.json()["id"], "type": "access", "exp": 1}, os.environ["JWT_SECRET_KEY"], algorithm="HS256")
    assert call("GET", "/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
