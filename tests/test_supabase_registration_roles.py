from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.config import Settings
from app.core import security
from app.models import CandidateProfile, EmployerProfile, User
from app.services.supabase_identity import IdentityMappingError, create_email_registered_user


def test_registration_intent_allows_only_public_roles_and_rejects_tampering(monkeypatch):
    settings = Settings(jwt_secret_key="x" * 64, jwt_issuer="test-issuer", jwt_audience="test-audience")
    monkeypatch.setattr(security, "get_settings", lambda: settings)

    token = security.create_registration_intent(email="employer@example.invalid", role="employer", organization_name="Example Labs")
    claims = security.decode_registration_intent(token)
    assert claims["role"] == "employer"
    assert claims["email"] == "employer@example.invalid"
    assert claims["organization_name"] == "Example Labs"

    with pytest.raises(ValueError, match="public_registration_role_required"):
        security.create_registration_intent(email="admin@example.invalid", role="administrator")
    with pytest.raises(ValueError, match="invalid_registration_intent"):
        security.decode_registration_intent(token[:-1] + ("a" if token[-1] != "a" else "b"))


class RecordingSession:
    def __init__(self):
        self.added = []
        self.scalar_values = iter([None, None])

    def scalar(self, _statement):
        return next(self.scalar_values)

    def add(self, value):
        self.added.append(value)

    def flush(self):
        for value in self.added:
            if isinstance(value, User) and value.id is None:
                value.id = uuid4()


def test_verified_employer_intent_creates_employer_profile_without_user_metadata():
    session = RecordingSession()
    claims = {"sub": "supabase-employer-sub", "email": "employer@example.invalid", "email_verified": True, "user_metadata": {"role": "administrator"}}
    user = create_email_registered_user(
        session,
        claims=claims,
        registration_intent={"email": "employer@example.invalid", "role": "employer", "organization_name": "Example Labs"},
    )

    assert user.role == "employer"
    assert any(isinstance(value, EmployerProfile) and value.organization_name == "Example Labs" for value in session.added)
    assert not any(isinstance(value, CandidateProfile) for value in session.added)


def test_verified_candidate_intent_creates_candidate_profile():
    session = RecordingSession()
    user = create_email_registered_user(
        session,
        claims={"sub": "supabase-candidate-sub", "email": "candidate@example.invalid", "email_verified": True},
        registration_intent={"email": "candidate@example.invalid", "role": "candidate", "display_name": "Fictional Candidate"},
    )

    assert user.role == "candidate"
    assert any(isinstance(value, CandidateProfile) and value.display_name == "Fictional Candidate" for value in session.added)


def test_registration_intent_cannot_change_verified_email():
    session = RecordingSession()
    with pytest.raises(IdentityMappingError, match="registration_intent_email_mismatch"):
        create_email_registered_user(
            session,
            claims={"sub": "supabase-sub", "email": "candidate@example.invalid", "email_verified": True},
            registration_intent={"email": "other@example.invalid", "role": "employer"},
        )
