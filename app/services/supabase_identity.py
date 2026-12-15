"""Explicit, auditable mapping between Supabase Auth and application users."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import CandidateProfile, SupabaseIdentityLink, User
from app.services.auth_service import normalize_email


class IdentityMappingError(ValueError):
    pass


def resolve_supabase_user(session: Session, claims: dict) -> User:
    subject = str(claims.get("sub", "")).strip()
    if not subject:
        raise IdentityMappingError("missing_identity_mapping")
    providers = claims.get("app_metadata", {}).get("providers", []) if isinstance(claims.get("app_metadata"), dict) else []
    provider = "google" if "google" in providers else "supabase"
    link = session.scalar(select(SupabaseIdentityLink).where(SupabaseIdentityLink.provider == provider, SupabaseIdentityLink.provider_subject == subject))
    if link is None:
        raise IdentityMappingError("missing_identity_mapping")
    user = session.get(User, link.application_user_id)
    if user is None or user.status != "active":
        raise IdentityMappingError("inactive_identity_mapping")
    return user


def create_google_candidate(session: Session, *, claims: dict) -> User:
    """Create a candidate for a verified Google subject, never by email-linking."""
    subject = str(claims.get("sub", "")).strip()
    email = normalize_email(str(claims.get("email", "")).strip())
    verified = bool(claims.get("email_verified"))
    providers = claims.get("app_metadata", {}).get("providers", []) if isinstance(claims.get("app_metadata"), dict) else []
    if not subject or not email or "google" not in providers or not verified:
        raise IdentityMappingError("verified_google_identity_required")
    if session.scalar(select(SupabaseIdentityLink).where(SupabaseIdentityLink.provider == "google", SupabaseIdentityLink.provider_subject == subject)):
        raise IdentityMappingError("identity_already_mapped")
    if session.scalar(select(User).where(User.email == email)):
        raise IdentityMappingError("email_already_registered; sign in with the existing identity")
    user = User(email=email, password_hash=None, role="candidate", status="active")
    session.add(user)
    session.flush()
    session.add(CandidateProfile(user_id=user.id, display_name=None))
    session.add(SupabaseIdentityLink(provider="google", provider_subject=subject, application_user_id=user.id, provider_email=email, email_verified_at=datetime.now(timezone.utc)))
    session.flush()
    return user


def create_email_candidate(session: Session, *, claims: dict) -> User:
    """Create a candidate only after Supabase email verification."""
    subject = str(claims.get("sub", "")).strip()
    email = normalize_email(str(claims.get("email", "")).strip())
    metadata = claims.get("user_metadata", {})
    verified = bool(claims.get("email_verified") or (isinstance(metadata, dict) and metadata.get("email_verified")))
    if not subject or not email or not verified:
        raise IdentityMappingError("verified_email_identity_required")
    if session.scalar(select(SupabaseIdentityLink).where(SupabaseIdentityLink.provider == "supabase", SupabaseIdentityLink.provider_subject == subject)):
        raise IdentityMappingError("identity_already_mapped")
    if session.scalar(select(User).where(User.email == email)):
        raise IdentityMappingError("email_already_registered; sign in with the existing identity")
    user = User(email=email, password_hash=None, role="candidate", status="active")
    session.add(user)
    session.flush()
    session.add(CandidateProfile(user_id=user.id, display_name=None))
    session.add(SupabaseIdentityLink(provider="supabase", provider_subject=subject, application_user_id=user.id, provider_email=email, email_verified_at=datetime.now(timezone.utc)))
    session.flush()
    return user


def create_explicit_supabase_link(session: Session, *, provider_subject: str, application_user_id, provider_email: str | None, email_verified: bool, explicit_confirmation: bool, approval_reference: str) -> SupabaseIdentityLink:
    """Create a link only after an external, approved ownership check.

    The application user is addressed by UUID. Email is an audit snapshot only
    and is never used to locate or auto-link an account.
    """
    if not explicit_confirmation or not approval_reference.strip():
        raise IdentityMappingError("explicit_link_approval_required")
    if not email_verified:
        raise IdentityMappingError("verified_email_required")
    subject = provider_subject.strip()
    if not subject:
        raise IdentityMappingError("provider_subject_required")
    user = session.get(User, application_user_id)
    if user is None:
        raise IdentityMappingError("application_user_not_found")
    if session.scalar(select(SupabaseIdentityLink).where(SupabaseIdentityLink.provider == "supabase", SupabaseIdentityLink.provider_subject == subject)) is not None:
        raise IdentityMappingError("duplicate_provider_identity")
    if session.scalar(select(SupabaseIdentityLink).where(SupabaseIdentityLink.provider == "supabase", SupabaseIdentityLink.application_user_id == application_user_id)) is not None:
        raise IdentityMappingError("application_user_already_linked")
    link = SupabaseIdentityLink(provider="supabase", provider_subject=subject, application_user_id=application_user_id, provider_email=normalize_email(provider_email) if provider_email else None, email_verified_at=datetime.now(timezone.utc))
    session.add(link)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise IdentityMappingError("duplicate_identity_mapping") from exc
    return link
