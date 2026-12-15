from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.api.dependencies import bearer, get_current_user, require_roles
from app.config import get_settings
from app.core.security import decode_token, hash_password, token_hash, verify_password
from app.core.supabase_auth import SupabaseAuthError, get_supabase_verifier
from app.database.session import get_db
from app.models import AuditLog, CandidateProfile, EmployerProfile, RefreshSession, User
from app.schemas.auth import ChangePasswordRequest, EmailActionResponse, EmailAddressRequest, EmailTokenRequest, LoginRequest, PasswordResetRequest, ProfileUpdateRequest, RefreshRequest, RegisterRequest, RegistrationResponse, StatusUpdateRequest, TokenResponse, UserResponse
from app.services.auth_service import authenticate, issue_tokens, normalize_email, register_user, revoke_all, rotate_refresh
from app.services.email_auth import EmailAuthError, create_pending_user, issue_recovery, reset_password, resend_verification, verify_email
from app.services.email_delivery import EmailDeliveryError
from app.services.supabase_identity import IdentityMappingError, create_email_candidate, create_google_candidate, resolve_supabase_user

router = APIRouter(prefix="/api/v1", tags=["auth"])


def _request_meta(request: Request) -> tuple[str | None, str | None]:
    return request.headers.get("user-agent"), request.client.host if request.client else None


def _ensure_local_auth_mode() -> None:
    if get_settings().auth_provider_mode.strip().lower() != "local":
        raise HTTPException(status_code=409, detail="Local password authentication is disabled; use the configured Supabase Auth client")


@router.post("/auth/register", response_model=UserResponse | RegistrationResponse, status_code=201)
def register(payload: RegisterRequest, session: Session = Depends(get_db)):
    _ensure_local_auth_mode()
    try:
        if get_settings().email_auth_enabled:
            create_pending_user(session, email=str(payload.email), password=payload.password, role=payload.role, display_name=payload.display_name, organization_name=payload.organization_name, settings=get_settings())
            return RegistrationResponse(message="If the address can receive mail, a confirmation link has been sent.")
        return register_user(session, email=str(payload.email), password=payload.password, role=payload.role, display_name=payload.display_name, organization_name=payload.organization_name)
    except EmailAuthError as exc:
        if exc.args and exc.args[0] == "account_already_exists":
            raise HTTPException(status_code=409, detail="Unable to create this account") from exc
        raise HTTPException(status_code=400, detail="Unable to create this account") from exc
    except EmailDeliveryError as exc:
        session.rollback()
        raise HTTPException(status_code=503, detail="Email delivery is temporarily unavailable") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/auth/verify-email", response_model=EmailActionResponse)
def verify_email_route(payload: EmailTokenRequest, session: Session = Depends(get_db)):
    if not get_settings().email_auth_enabled:
        raise HTTPException(status_code=404, detail="Email verification is not enabled")
    try:
        verify_email(session, payload.token, get_settings())
    except EmailAuthError as exc:
        raise HTTPException(status_code=400, detail="This confirmation link is invalid, expired, or already used") from exc
    return EmailActionResponse(message="Email confirmed. You can now sign in.")


@router.post("/auth/resend-verification", response_model=EmailActionResponse, status_code=202)
def resend_verification(payload: EmailAddressRequest, session: Session = Depends(get_db)):
    if not get_settings().email_auth_enabled:
        raise HTTPException(status_code=404, detail="Email verification is not enabled")
    try:
        resend_verification(session, str(payload.email), get_settings())
    except EmailAuthError:
        pass
    except EmailDeliveryError as exc:
        session.rollback()
        raise HTTPException(status_code=503, detail="Email delivery is temporarily unavailable") from exc
    return EmailActionResponse(message="If the address can receive mail, a confirmation link has been sent.")


@router.post("/auth/forgot-password", response_model=EmailActionResponse, status_code=202)
def forgot_password(payload: EmailAddressRequest, session: Session = Depends(get_db)):
    if not get_settings().email_auth_enabled:
        raise HTTPException(status_code=404, detail="Password recovery is not enabled")
    try:
        issue_recovery(session, str(payload.email), get_settings())
    except EmailAuthError:
        pass
    except EmailDeliveryError as exc:
        session.rollback()
        raise HTTPException(status_code=503, detail="Email delivery is temporarily unavailable") from exc
    return EmailActionResponse(message="If an account exists for that address, recovery instructions have been sent.")


@router.post("/auth/reset-password", response_model=None, status_code=204)
def reset_password_route(payload: PasswordResetRequest, session: Session = Depends(get_db)):
    if not get_settings().email_auth_enabled:
        raise HTTPException(status_code=404, detail="Password recovery is not enabled")
    try:
        reset_password(session, payload.token, payload.new_password, get_settings())
    except EmailAuthError as exc:
        raise HTTPException(status_code=400, detail="This recovery link is invalid, expired, or already used") from exc


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, session: Session = Depends(get_db)):
    _ensure_local_auth_mode()
    user = authenticate(session, str(payload.email), payload.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    access, refresh = issue_tokens(session, user, user_agent=request.headers.get("user-agent"), ip_address=request.client.host if request.client else None)
    return TokenResponse(access_token=access, refresh_token=refresh, expires_in=15 * 60)


@router.post("/auth/oauth/google", response_model=UserResponse)
def google_oauth_onboard(credentials=Depends(bearer), session: Session = Depends(get_db)):
    """Map a verified Google subject or create a new candidate account.

    Existing application emails are never auto-linked and roles are fixed to
    candidate for new OAuth identities.
    """
    if get_settings().auth_provider_mode.strip().lower() != "supabase" or credentials is None:
        raise HTTPException(status_code=401, detail="Google authentication is unavailable")
    settings = get_settings()
    try:
        claims = get_supabase_verifier(settings.supabase_jwks_url, settings.supabase_issuer, settings.supabase_jwt_audience, settings.supabase_url, settings.supabase_publishable_key, settings.supabase_auth_timeout_seconds).verify(credentials.credentials)
        providers = claims.get("app_metadata", {}).get("providers", []) if isinstance(claims.get("app_metadata"), dict) else []
        if "google" not in providers:
            raise IdentityMappingError("google_identity_required")
        existing = resolve_supabase_user(session, claims)
        return existing
    except IdentityMappingError as exc:
        if str(exc) not in {"missing_identity_mapping"}:
            raise HTTPException(status_code=403, detail="This Google identity cannot be linked automatically") from exc
        try:
            return create_google_candidate(session, claims=claims)
        except IdentityMappingError as create_exc:
            raise HTTPException(status_code=409, detail=str(create_exc)) from create_exc
    except (SupabaseAuthError, RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Invalid Google authentication credentials") from exc


@router.post("/auth/oauth/email", response_model=UserResponse)
def email_oauth_onboard(credentials=Depends(bearer), session: Session = Depends(get_db)):
    if get_settings().auth_provider_mode.strip().lower() != "supabase" or credentials is None:
        raise HTTPException(status_code=401, detail="Supabase authentication is unavailable")
    settings = get_settings()
    try:
        claims = get_supabase_verifier(settings.supabase_jwks_url, settings.supabase_issuer, settings.supabase_jwt_audience, settings.supabase_url, settings.supabase_publishable_key, settings.supabase_auth_timeout_seconds).verify(credentials.credentials)
        return resolve_supabase_user(session, claims)
    except IdentityMappingError as exc:
        if str(exc) != "missing_identity_mapping":
            raise HTTPException(status_code=403, detail="This verified identity cannot be linked automatically") from exc
        try:
            return create_email_candidate(session, claims=claims)
        except IdentityMappingError as create_exc:
            raise HTTPException(status_code=409, detail=str(create_exc)) from create_exc
    except (SupabaseAuthError, RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Invalid Supabase authentication credentials") from exc


@router.post("/auth/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, request: Request, session: Session = Depends(get_db)):
    _ensure_local_auth_mode()
    try:
        access, refresh_token = rotate_refresh(session, payload.refresh_token, user_agent=request.headers.get("user-agent"), ip_address=request.client.host if request.client else None)
    except (ValueError, HTTPException) as exc:
        if isinstance(exc, HTTPException):
            raise
        raise HTTPException(status_code=401, detail="Invalid refresh token") from exc
    return TokenResponse(access_token=access, refresh_token=refresh_token, expires_in=15 * 60)


@router.post("/auth/logout", status_code=204)
def logout(payload: RefreshRequest, session: Session = Depends(get_db)):
    _ensure_local_auth_mode()
    session_row = session.scalar(select(RefreshSession).where(RefreshSession.token_hash == token_hash(payload.refresh_token)))
    if session_row and session_row.revoked_at is None:
        session_row.revoked_at = datetime.now(timezone.utc)


@router.post("/auth/logout-all", status_code=204)
def logout_all(user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    _ensure_local_auth_mode()
    revoke_all(session, user.id)


@router.get("/auth/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/auth/change-password", status_code=204)
def change_password(payload: ChangePasswordRequest, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    _ensure_local_auth_mode()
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
def list_users(offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100), role: str | None = Query(None, pattern="^(candidate|employer|administrator)$"), account_status: str | None = Query(None, alias="status", pattern="^(active|disabled)$"), search: str | None = Query(None, max_length=320), user: User = Depends(require_roles("administrator")), session: Session = Depends(get_db)):
    conditions = []
    if role:
        conditions.append(User.role == role)
    if account_status:
        conditions.append(User.status == account_status)
    if search:
        conditions.append(User.email.ilike(f"%{search}%"))
    return list(session.scalars(select(User).where(*conditions).order_by(User.created_at).offset(offset).limit(limit)).all())


@router.patch("/admin/users/{user_id}/status", response_model=UserResponse)
def update_user_status(user_id: str, payload: StatusUpdateRequest, user: User = Depends(require_roles("administrator")), session: Session = Depends(get_db)):
    target = session.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="User not found")
    if target.id == user.id and payload.status == "disabled":
        raise HTTPException(status_code=400, detail="Administrators cannot disable their own account")
    if target.role == "administrator" and payload.status == "disabled":
        active_admins = session.scalar(select(func.count()).select_from(User).where(User.role == "administrator", User.status == "active")) or 0
        if active_admins <= 1:
            raise HTTPException(status_code=409, detail="The last active administrator cannot be disabled")
    target.status = payload.status
    if payload.status == "disabled":
        revoke_all(session, target.id)
    session.add(AuditLog(actor_user_id=user.id, action="user.status.updated", resource_type="user", resource_id=target.id, details={"status": payload.status, "outcome": "completed"}))
    return target
