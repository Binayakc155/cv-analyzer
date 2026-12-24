from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import jwt
import pytest

from app.config import Settings
from app.core.supabase_auth import SupabaseAuthError, SupabaseTokenVerifier
from app.models import User
from app.services.supabase_identity import IdentityMappingError, create_explicit_supabase_link, resolve_supabase_user


def supabase_settings(**overrides):
    values = {
        "auth_provider_mode": "supabase",
        "supabase_project_ref": "webmgxidfqqiviconzhg",
        "supabase_url": "https://webmgxidfqqiviconzhg.supabase.co",
        "supabase_issuer": "https://webmgxidfqqiviconzhg.supabase.co/auth/v1",
        "supabase_jwks_url": "https://webmgxidfqqiviconzhg.supabase.co/auth/v1/.well-known/jwks.json",
        "supabase_jwt_audience": "authenticated",
    }
    values.update(overrides)
    return Settings(**values)


def test_supabase_mode_requires_https_configuration():
    with pytest.raises(RuntimeError, match="SUPABASE_URL"):
        SupabaseTokenVerifier(supabase_settings(supabase_url="http://insecure.example"))


def test_asymmetric_supabase_token_validates_issuer_audience_and_user_role(monkeypatch):
    settings = supabase_settings()
    fake_jwks = SimpleNamespace(get_signing_key_from_jwt=lambda token: SimpleNamespace(key="public-key"))
    verifier = SupabaseTokenVerifier(settings, jwks_client=fake_jwks)
    monkeypatch.setattr(jwt, "get_unverified_header", lambda token: {"alg": "RS256"})
    observed = {}

    def decode(token, key, **kwargs):
        observed.update(kwargs)
        return {"sub": str(uuid4()), "role": "authenticated", "iss": settings.supabase_issuer, "aud": "authenticated", "exp": 2, "iat": 1}

    monkeypatch.setattr(jwt, "decode", decode)
    claims = verifier.verify("header.payload.signature")
    assert claims["role"] == "authenticated"
    assert observed["issuer"] == settings.supabase_issuer
    assert observed["audience"] == ["authenticated"]
    assert observed["algorithms"] == ["RS256"]


def test_supabase_token_rejects_anonymous_and_unsupported_algorithms(monkeypatch):
    settings = supabase_settings()
    verifier = SupabaseTokenVerifier(settings, jwks_client=SimpleNamespace(get_signing_key_from_jwt=lambda token: SimpleNamespace(key="key")))
    monkeypatch.setattr(jwt, "get_unverified_header", lambda token: {"alg": "none"})
    with pytest.raises(SupabaseAuthError, match="unsupported_algorithm"):
        verifier.verify("header.payload.signature")
    with pytest.raises(SupabaseAuthError, match="not_authenticated_user"):
        verifier._validate_user_claims({"sub": "subject", "role": "authenticated", "is_anonymous": True})


def test_legacy_hs256_requires_auth_server_key_and_never_accepts_shared_secret(monkeypatch):
    verifier = SupabaseTokenVerifier(supabase_settings(), jwks_client=SimpleNamespace(get_signing_key_from_jwt=lambda token: SimpleNamespace(key="key")))
    monkeypatch.setattr(jwt, "get_unverified_header", lambda token: {"alg": "HS256"})
    with pytest.raises(SupabaseAuthError, match="shared_secret_verification_not_configured"):
        verifier.verify("header.payload.signature")


def test_fetch_user_uses_trusted_email_confirmed_at_when_jwt_claim_is_absent():
    class Response:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b'{"id":"subject","email":"candidate@example.invalid","email_confirmed_at":"2026-12-17T00:00:00Z"}'

    observed = {}

    def opener(request, timeout):
        observed["authorization"] = request.headers.get("Authorization")
        observed["apikey_present"] = bool(request.headers.get("apikey") or request.headers.get("Apikey"))
        return Response()

    verifier = SupabaseTokenVerifier(supabase_settings(supabase_publishable_key="publishable"), opener=opener)
    user = verifier.fetch_user("access-token")
    assert user["email_confirmed_at"]
    assert observed == {"authorization": "Bearer access-token", "apikey_present": True}


def test_invalid_signature_issuer_and_audience_are_rejected(monkeypatch):
    settings = supabase_settings()
    verifier = SupabaseTokenVerifier(settings, jwks_client=SimpleNamespace(get_signing_key_from_jwt=lambda token: SimpleNamespace(key="public-key")))
    monkeypatch.setattr(jwt, "get_unverified_header", lambda token: {"alg": "RS256"})
    for error in (jwt.InvalidSignatureError("bad signature"), jwt.InvalidIssuerError("bad issuer"), jwt.InvalidAudienceError("bad audience"), jwt.ExpiredSignatureError("expired")):
        monkeypatch.setattr(jwt, "decode", lambda *args, error=error, **kwargs: (_ for _ in ()).throw(error))
        with pytest.raises(SupabaseAuthError, match="invalid_token"):
            verifier.verify("header.payload.signature")


def test_identity_link_requires_verified_explicit_approval_and_does_not_lookup_by_email():
    application_user = User(id=uuid4(), email="existing@example.invalid", role="candidate", status="active")
    session = SimpleNamespace(get=lambda model, identity: application_user, scalar=lambda statement: None, add=lambda link: None, flush=lambda: None)
    with pytest.raises(IdentityMappingError, match="verified_email_required"):
        create_explicit_supabase_link(session, provider_subject="provider-subject", application_user_id=application_user.id, provider_email=application_user.email, email_verified=False, explicit_confirmation=True, approval_reference="ticket-1")
    with pytest.raises(IdentityMappingError, match="explicit_link_approval_required"):
        create_explicit_supabase_link(session, provider_subject="provider-subject", application_user_id=application_user.id, provider_email=application_user.email, email_verified=True, explicit_confirmation=False, approval_reference="ticket-1")
    link = create_explicit_supabase_link(session, provider_subject="provider-subject", application_user_id=application_user.id, provider_email=application_user.email, email_verified=True, explicit_confirmation=True, approval_reference="ticket-1")
    assert link.application_user_id == application_user.id
    assert link.provider_subject == "provider-subject"


def test_identity_link_rejects_duplicate_provider_identity():
    application_user = User(id=uuid4(), email="existing@example.invalid", role="candidate", status="active")
    existing = object()
    session = SimpleNamespace(get=lambda model, identity: application_user, scalar=lambda statement: existing, add=lambda link: None, flush=lambda: None)
    with pytest.raises(IdentityMappingError, match="duplicate_provider_identity"):
        create_explicit_supabase_link(session, provider_subject="provider-subject", application_user_id=application_user.id, provider_email=None, email_verified=True, explicit_confirmation=True, approval_reference="ticket-1")


def test_identity_resolution_requires_mapping_and_uses_database_role():
    user = User(id=uuid4(), email="candidate@example.invalid", role="candidate", status="active")
    missing = SimpleNamespace(scalar=lambda statement: None, get=lambda model, identity: None)
    with pytest.raises(IdentityMappingError, match="missing_identity_mapping"):
        resolve_supabase_user(missing, {"sub": "missing"})
    link = SimpleNamespace(application_user_id=user.id)
    mapped = SimpleNamespace(scalar=lambda statement: link, get=lambda model, identity: user)
    resolved = resolve_supabase_user(mapped, {"sub": "provider-subject", "role": "authenticated", "user_metadata": {"role": "administrator"}})
    assert resolved.id == user.id
    assert resolved.role == "candidate"


def test_email_provisioning_rejects_rebinding_an_already_linked_application_user():
    from app.services.supabase_identity import create_email_candidate

    user = User(id=uuid4(), email="existing@example.invalid", role="candidate", status="active")
    existing_link = SimpleNamespace(application_user_id=user.id, provider="supabase")
    calls = iter([None, user, existing_link])
    session = SimpleNamespace(scalar=lambda statement: next(calls), add=lambda value: None, flush=lambda: None)
    claims = {"sub": "new-subject", "email": user.email, "email_verified": True}
    with pytest.raises(IdentityMappingError, match="application_user_already_linked"):
        create_email_candidate(session, claims=claims)
