from __future__ import annotations

import secrets
import threading
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.security import create_token, hash_password, new_refresh_token, token_hash, verify_password
from app.models import CandidateProfile, EmployerProfile, RefreshSession, User


GENERIC_AUTH_ERROR = "Invalid email or password"
_failed_logins: dict[str, list[datetime]] = defaultdict(list)
_failed_lock = threading.Lock()


def normalize_email(email: str) -> str:
    return email.strip().casefold()


def register_user(session: Session, *, email: str, password: str, role: str, display_name: str | None = None, organization_name: str | None = None) -> User:
    email = normalize_email(email)
    if session.scalar(select(User).where(User.email == email)):
        raise ValueError("An account with this email already exists")
    user = User(email=email, password_hash=hash_password(password), role=role, status="active")
    session.add(user)
    session.flush()
    if role == "candidate":
        session.add(CandidateProfile(user_id=user.id, display_name=display_name))
    elif role == "employer":
        session.add(EmployerProfile(user_id=user.id, organization_name=organization_name or "Unnamed organization"))
    session.flush()
    return user


def issue_tokens(session: Session, user: User, *, user_agent: str | None = None, ip_address: str | None = None):
    session_id = UUID(str(__import__("uuid").uuid4()))
    refresh, expires = new_refresh_token(subject=str(user.id), role=user.role, session_id=str(session_id))
    session.add(RefreshSession(id=session_id, user_id=user.id, token_hash=token_hash(refresh), expires_at=expires, user_agent=user_agent, ip_address=ip_address))
    access = create_token(subject=str(user.id), role=user.role, token_type="access", expires_delta=timedelta(minutes=get_settings().access_token_minutes))
    return access, refresh


def authenticate(session: Session, email: str, password: str) -> User | None:
    normalized = normalize_email(email)
    now = datetime.now(timezone.utc)
    with _failed_lock:
        _failed_logins[normalized] = [stamp for stamp in _failed_logins[normalized] if (now - stamp).total_seconds() < 300]
        if len(_failed_logins[normalized]) >= 5:
            return None
    user = session.scalar(select(User).where(User.email == normalized))
    if not user or user.status != "active" or not verify_password(password, user.password_hash):
        with _failed_lock:
            _failed_logins[normalized].append(now)
        return None
    with _failed_lock:
        _failed_logins.pop(normalized, None)
    return user


def rotate_refresh(session: Session, refresh_token: str, *, user_agent: str | None = None, ip_address: str | None = None):
    from app.core.security import decode_token
    claims = decode_token(refresh_token, expected_type="refresh")
    session_row = session.scalar(select(RefreshSession).where(RefreshSession.id == UUID(claims["sid"])))
    now = datetime.now(timezone.utc)
    if not session_row or session_row.revoked_at or session_row.expires_at <= now or not secrets.compare_digest(session_row.token_hash, token_hash(refresh_token)):
        raise ValueError("Invalid refresh token")
    user = session.get(User, UUID(claims["sub"]))
    if not user or user.status != "active":
        raise ValueError("Invalid refresh token")
    session_row.revoked_at = now
    access, replacement = issue_tokens(session, user, user_agent=user_agent, ip_address=ip_address)
    session.flush()
    replacement_row = session.scalar(select(RefreshSession).where(RefreshSession.token_hash == token_hash(replacement)))
    session_row.replaced_by_id = replacement_row.id if replacement_row else None
    return access, replacement


def revoke_all(session: Session, user_id: UUID) -> None:
    session.execute(update(RefreshSession).where(RefreshSession.user_id == user_id, RefreshSession.revoked_at.is_(None)).values(revoked_at=datetime.now(timezone.utc)))
