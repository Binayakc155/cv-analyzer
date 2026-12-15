"""Phase 16C local email-auth acceptance using a mocked delivery boundary."""

import asyncio
import os
import re
import uuid

import httpx
import pytest

from app.config import Settings
from app.database.session import SessionLocal
from app.main import app
from app.models import CandidateProfile, EmailAuthToken, RefreshSession, User


pytestmark = pytest.mark.skipif(not os.getenv("DATABASE_URL"), reason="DATABASE_URL is not configured")


def call(method: str, path: str, **kwargs):
    async def request():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(request())


def test_email_verification_and_password_recovery_are_single_use(monkeypatch):
    from app.api.routes import auth as auth_routes
    import app.services.email_auth as email_auth

    sent = []
    settings = Settings(email_auth_enabled=True, auth_email_delivery="mock", auth_email_base_url="http://frontend.test", auth_email_min_resend_seconds=0)
    monkeypatch.setattr(auth_routes, "get_settings", lambda: settings)
    monkeypatch.setattr(email_auth, "build_email_delivery", lambda configured: type("Capture", (), {"send": lambda self, message: sent.append(message)})())

    suffix = uuid.uuid4().hex
    email = f"phase16c-{suffix}@example.com"
    password = "InitialPassword123"
    new_password = "RecoveredPassword456"
    registered = call("POST", "/api/v1/auth/register", json={"email": email, "password": password, "role": "candidate", "display_name": "Fictional Email Candidate"})
    assert registered.status_code == 201
    assert registered.json()["verification_required"] is True
    assert sent and "/verify-email?token=" in sent[-1].text
    verify_token = re.search(r"token=([^\s]+)", sent[-1].text).group(1)
    assert call("POST", "/api/v1/auth/login", json={"email": email, "password": password}).status_code == 401
    assert call("POST", "/api/v1/auth/verify-email", json={"token": verify_token}).status_code == 200
    assert call("POST", "/api/v1/auth/verify-email", json={"token": verify_token}).status_code == 400
    login = call("POST", "/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    refresh_token = login.json()["refresh_token"]

    unknown = call("POST", "/api/v1/auth/forgot-password", json={"email": f"missing-{suffix}@example.com"})
    known = call("POST", "/api/v1/auth/forgot-password", json={"email": email})
    assert unknown.status_code == known.status_code == 202
    assert unknown.json() == known.json()
    recovery_token = re.search(r"token=([^\s]+)", sent[-1].text).group(1)
    assert call("POST", "/api/v1/auth/reset-password", json={"token": recovery_token, "new_password": new_password}).status_code == 204
    assert call("POST", "/api/v1/auth/reset-password", json={"token": recovery_token, "new_password": new_password}).status_code == 400
    assert call("POST", "/api/v1/auth/refresh", json={"refresh_token": refresh_token}).status_code == 401
    assert call("POST", "/api/v1/auth/login", json={"email": email, "password": password}).status_code == 401
    assert call("POST", "/api/v1/auth/login", json={"email": email, "password": new_password}).status_code == 200

    assert SessionLocal is not None
    with SessionLocal.begin() as session:
        user = session.query(User).filter(User.email == email).one()
        session.query(EmailAuthToken).filter(EmailAuthToken.user_id == user.id).delete(synchronize_session=False)
        session.query(RefreshSession).filter(RefreshSession.user_id == user.id).delete(synchronize_session=False)
        if user.candidate_profile:
            session.delete(user.candidate_profile)
        session.delete(user)
