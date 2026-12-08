from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException, status
from pwdlib import PasswordHash

from app.config import get_settings

password_hash = PasswordHash.recommended()
ALGORITHM = "HS256"


def hash_password(value: str) -> str:
    return password_hash.hash(value)


def verify_password(value: str, hashed: str | None) -> bool:
    return bool(hashed) and password_hash.verify(value, hashed)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def create_token(*, subject: str, role: str, token_type: str, expires_delta: timedelta, session_id: str | None = None) -> str:
    settings = get_settings()
    if not settings.jwt_secret_key or settings.jwt_secret_key == "change-me-in-development-only":
        raise RuntimeError("JWT_SECRET_KEY must be configured with a non-default secret")
    now = _now()
    claims = {
        "sub": subject,
        "role": role,
        "type": token_type,
        "jti": str(uuid.uuid4()),
        "iat": now,
        "nbf": now,
        "exp": now + expires_delta,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
    }
    if session_id:
        claims["sid"] = session_id
    return jwt.encode(claims, settings.jwt_secret_key, algorithm=ALGORITHM)


def decode_token(token: str, expected_type: str = "access") -> dict:
    settings = get_settings()
    try:
        claims = jwt.decode(token, settings.jwt_secret_key, algorithms=[ALGORITHM], issuer=settings.jwt_issuer, audience=settings.jwt_audience, options={"require": ["sub", "type", "exp", "iat", "nbf", "iss", "aud", "jti"]})
    except (jwt.PyJWTError, RuntimeError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication credentials") from exc
    if claims.get("type") != expected_type:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication credentials")
    return claims


def new_refresh_token(*, subject: str, role: str, session_id: str) -> tuple[str, datetime]:
    expires = _now() + timedelta(days=get_settings().refresh_token_days)
    return create_token(subject=subject, role=role, token_type="refresh", expires_delta=expires - _now(), session_id=session_id), expires
