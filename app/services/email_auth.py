"""Local email verification and password recovery service.

Only token hashes are persisted. Raw tokens are delivered to the configured
email boundary and are never logged or included in reports.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import Settings
from app.core.security import hash_password
from app.models import EmailAuthToken, User
from app.services.auth_service import normalize_email, revoke_all
from app.services.email_delivery import AuthEmail, EmailDeliveryError, build_email_delivery

VERIFY_PURPOSE = "verify_email"
RECOVERY_PURPOSE = "password_recovery"


class EmailAuthError(ValueError):
    pass


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _token(session: Session, user: User, purpose: str, settings: Settings) -> str:
    now = _now()
    recent = session.scalar(select(EmailAuthToken).where(EmailAuthToken.email_key_hash == _hash(normalize_email(user.email)), EmailAuthToken.purpose == purpose, EmailAuthToken.created_at >= now - timedelta(seconds=settings.auth_email_min_resend_seconds)).limit(1))
    if recent is not None:
        raise EmailAuthError("rate_limited")
    session.execute(update(EmailAuthToken).where(EmailAuthToken.user_id == user.id, EmailAuthToken.purpose == purpose, EmailAuthToken.used_at.is_(None)).values(used_at=now))
    raw = secrets.token_urlsafe(40)
    session.add(EmailAuthToken(user_id=user.id, purpose=purpose, token_hash=_hash(raw), email_key_hash=_hash(normalize_email(user.email)), expires_at=now + timedelta(minutes=settings.auth_email_token_ttl_minutes)))
    return raw


def _message(settings: Settings, user: User, purpose: str, raw: str) -> AuthEmail:
    if purpose == VERIFY_PURPOSE:
        path, subject, action = "/verify-email", "Confirm your CV Analyzer email", "Confirm email address"
    else:
        path, subject, action = "/reset-password", "Reset your CV Analyzer password", "Reset password"
    url = f"{settings.auth_email_base_url}{path}?token={raw}"
    text = f"Use this CV Analyzer link to {action.lower()}: {url}\n\nIf you did not request this, you can ignore this message."
    html = f"<p>Use this CV Analyzer link to {action.lower()}:</p><p><a href=\"{url}\">{action}</a></p><p>If you did not request this, you can ignore this message.</p>"
    return AuthEmail(recipient=user.email, subject=subject, text=text, html=html)


def _send(settings: Settings, user: User, purpose: str, raw: str) -> None:
    try:
        build_email_delivery(settings).send(_message(settings, user, purpose, raw))
    except EmailDeliveryError:
        raise
    except Exception as exc:  # pragma: no cover
        raise EmailDeliveryError("email_delivery_failed") from exc


def create_pending_user(session: Session, *, email: str, password: str, role: str, display_name: str | None, organization_name: str | None, settings: Settings) -> User:
    from app.models import CandidateProfile, EmployerProfile
    normalized = normalize_email(email)
    if session.scalar(select(User).where(User.email == normalized)):
        raise EmailAuthError("account_already_exists")
    user = User(email=normalized, password_hash=hash_password(password), role=role, status="pending_verification")
    session.add(user)
    session.flush()
    if role == "candidate":
        session.add(CandidateProfile(user_id=user.id, display_name=display_name))
    else:
        session.add(EmployerProfile(user_id=user.id, organization_name=organization_name or "Unnamed organization"))
    raw = _token(session, user, VERIFY_PURPOSE, settings)
    _send(settings, user, VERIFY_PURPOSE, raw)
    return user


def _consume(session: Session, raw: str, purpose: str, settings: Settings) -> User:
    row = session.scalar(select(EmailAuthToken).where(EmailAuthToken.token_hash == _hash(raw), EmailAuthToken.purpose == purpose))
    now = _now()
    if row is None or row.used_at is not None or row.expires_at <= now:
        raise EmailAuthError("invalid_or_expired_token")
    user = session.get(User, row.user_id)
    if user is None:
        raise EmailAuthError("invalid_or_expired_token")
    row.used_at = now
    return user


def verify_email(session: Session, raw: str, settings: Settings) -> User:
    user = _consume(session, raw, VERIFY_PURPOSE, settings)
    if user.status == "disabled":
        raise EmailAuthError("account_disabled")
    user.status = "active"
    return user


def issue_recovery(session: Session, email: str, settings: Settings) -> None:
    user = session.scalar(select(User).where(User.email == normalize_email(email)))
    if user is None or user.status != "active":
        return
    raw = _token(session, user, RECOVERY_PURPOSE, settings)
    _send(settings, user, RECOVERY_PURPOSE, raw)


def resend_verification(session: Session, email: str, settings: Settings) -> None:
    user = session.scalar(select(User).where(User.email == normalize_email(email)))
    if user is None or user.status != "pending_verification":
        return
    raw = _token(session, user, VERIFY_PURPOSE, settings)
    _send(settings, user, VERIFY_PURPOSE, raw)


def reset_password(session: Session, raw: str, new_password: str, settings: Settings) -> None:
    user = _consume(session, raw, RECOVERY_PURPOSE, settings)
    if user.status != "active":
        raise EmailAuthError("account_unavailable")
    user.password_hash = hash_password(new_password)
    revoke_all(session, user.id)
