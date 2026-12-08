from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_roles
from app.core.security import decode_token, hash_password, token_hash, verify_password
from app.database.session import get_db
from app.models import CandidateProfile, EmployerProfile, RefreshSession, User
from app.schemas.auth import ChangePasswordRequest, LoginRequest, ProfileUpdateRequest, RefreshRequest, RegisterRequest, StatusUpdateRequest, TokenResponse, UserResponse
from app.services.auth_service import authenticate, issue_tokens, normalize_email, register_user, revoke_all, rotate_refresh

router = APIRouter(prefix="/api/v1", tags=["auth"])


def _request_meta(request: Request) -> tuple[str | None, str | None]:
    return request.headers.get("user-agent"), request.client.host if request.client else None


@router.post("/auth/register", response_model=UserResponse, status_code=201)
def register(payload: RegisterRequest, session: Session = Depends(get_db)):
    try:
        return register_user(session, email=str(payload.email), password=payload.password, role=payload.role, display_name=payload.display_name, organization_name=payload.organization_name)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, session: Session = Depends(get_db)):
    user = authenticate(session, str(payload.email), payload.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    access, refresh = issue_tokens(session, user, user_agent=request.headers.get("user-agent"), ip_address=request.client.host if request.client else None)
    return TokenResponse(access_token=access, refresh_token=refresh, expires_in=15 * 60)


@router.post("/auth/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, request: Request, session: Session = Depends(get_db)):
    try:
        access, refresh_token = rotate_refresh(session, payload.refresh_token, user_agent=request.headers.get("user-agent"), ip_address=request.client.host if request.client else None)
    except (ValueError, HTTPException) as exc:
        if isinstance(exc, HTTPException):
            raise
        raise HTTPException(status_code=401, detail="Invalid refresh token") from exc
    return TokenResponse(access_token=access, refresh_token=refresh_token, expires_in=15 * 60)


@router.post("/auth/logout", status_code=204)
def logout(payload: RefreshRequest, session: Session = Depends(get_db)):
    session_row = session.scalar(select(RefreshSession).where(RefreshSession.token_hash == token_hash(payload.refresh_token)))
    if session_row and session_row.revoked_at is None:
        session_row.revoked_at = datetime.now(timezone.utc)


@router.post("/auth/logout-all", status_code=204)
def logout_all(user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    revoke_all(session, user.id)


@router.get("/auth/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/auth/change-password", status_code=204)
def change_password(payload: ChangePasswordRequest, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.password_hash = hash_password(payload.new_password)
    revoke_all(session, user.id)


@router.get("/users/me", response_model=UserResponse)
def get_me(user: User = Depends(get_current_user)):
    return user


@router.patch("/users/me", response_model=UserResponse)
def update_me(payload: ProfileUpdateRequest, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    if user.candidate_profile:
        if payload.display_name is not None:
            user.candidate_profile.display_name = payload.display_name
        if payload.location is not None:
            user.candidate_profile.location = payload.location
    if user.employer_profile and payload.organization_name is not None:
        user.employer_profile.organization_name = payload.organization_name
    session.flush()
    return user


@router.get("/admin/users", response_model=list[UserResponse])
def list_users(user: User = Depends(require_roles("administrator")), session: Session = Depends(get_db)):
    return list(session.scalars(select(User).order_by(User.created_at)).all())


@router.patch("/admin/users/{user_id}/status", response_model=UserResponse)
def update_user_status(user_id: str, payload: StatusUpdateRequest, user: User = Depends(require_roles("administrator")), session: Session = Depends(get_db)):
    target = session.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="User not found")
    target.status = payload.status
    if payload.status == "disabled":
        revoke_all(session, target.id)
    return target
