from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.security import decode_token
from app.core.supabase_auth import SupabaseAuthError, get_supabase_verifier
from app.database.session import get_db
from app.models import User
from app.services.supabase_identity import IdentityMappingError, resolve_supabase_user

bearer = HTTPBearer(auto_error=False)


def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), session: Session = Depends(get_db)) -> User:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required", headers={"WWW-Authenticate": "Bearer"})
    if get_settings().auth_provider_mode.strip().lower() == "supabase":
        settings = get_settings()
        try:
            claims = get_supabase_verifier(settings.supabase_jwks_url, settings.supabase_issuer, settings.supabase_jwt_audience, settings.supabase_url, settings.supabase_publishable_key, settings.supabase_auth_timeout_seconds).verify(credentials.credentials)
            user = resolve_supabase_user(session, claims)
        except (SupabaseAuthError, IdentityMappingError, RuntimeError, ValueError) as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication credentials", headers={"WWW-Authenticate": "Bearer"}) from exc
    else:
        claims = decode_token(credentials.credentials)
        user = session.get(User, claims["sub"])
    if user is None or user.status != "active":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication credentials", headers={"WWW-Authenticate": "Bearer"})
    return user


def require_roles(*roles: str):
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return user
    return dependency
