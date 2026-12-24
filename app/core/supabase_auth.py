"""Fail-closed verification for access tokens issued by Supabase Auth."""

from __future__ import annotations

import json
from functools import lru_cache
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import jwt

from app.config import Settings, get_settings


class SupabaseAuthError(ValueError):
    """Raised for invalid, unsupported, or unverifiable Supabase credentials."""


def _allowed_audiences(settings: Settings) -> list[str]:
    return [item.strip() for item in settings.supabase_jwt_audience.split(",") if item.strip()]


class SupabaseTokenVerifier:
    def __init__(self, settings: Settings, jwks_client=None, opener=urlopen):
        settings.validate_auth_configuration()
        self.settings = settings
        self.jwks_client = jwks_client or jwt.PyJWKClient(settings.supabase_jwks_url, cache_jwk_set=True, lifespan=600)
        self.opener = opener

    def verify(self, token: str) -> dict:
        if not token or token.count(".") != 2:
            raise SupabaseAuthError("invalid_token")
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError as exc:
            raise SupabaseAuthError("invalid_token") from exc
        algorithm = str(header.get("alg", ""))
        if algorithm.startswith("HS"):
            return self._verify_shared_secret_via_auth_server(token)
        if algorithm not in {"ES256", "ES384", "ES512", "RS256", "RS384", "RS512", "PS256", "PS384", "PS512", "EdDSA"}:
            raise SupabaseAuthError("unsupported_algorithm")
        try:
            signing_key = self.jwks_client.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token,
                signing_key,
                algorithms=[algorithm],
                issuer=self.settings.supabase_issuer,
                audience=_allowed_audiences(self.settings),
                options={"require": ["sub", "exp", "iat", "iss", "aud"]},
                leeway=10,
            )
        except (jwt.PyJWTError, RuntimeError) as exc:
            raise SupabaseAuthError("invalid_token") from exc
        self._validate_user_claims(claims)
        return claims

    def _verify_shared_secret_via_auth_server(self, token: str) -> dict:
        """Use Supabase's Auth user endpoint for legacy HS256 projects."""
        if not self.settings.supabase_publishable_key:
            raise SupabaseAuthError("shared_secret_verification_not_configured")
        request = Request(
            f"{self.settings.supabase_url}/auth/v1/user",
            headers={"apikey": self.settings.supabase_publishable_key, "Authorization": f"Bearer {token}"},
            method="GET",
        )
        try:
            with self.opener(request, timeout=self.settings.supabase_auth_timeout_seconds) as response:
                if response.status != 200:
                    raise SupabaseAuthError("invalid_token")
                body = json.loads(response.read().decode("utf-8"))
        except SupabaseAuthError:
            raise
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
            raise SupabaseAuthError("auth_server_unavailable") from exc
        subject = body.get("id")
        if not isinstance(subject, str) or not subject:
            raise SupabaseAuthError("invalid_token")
        unverified = jwt.decode(token, options={"verify_signature": False})
        claims = {**unverified, "sub": subject}
        self._validate_user_claims(claims, require_issuer_audience=False)
        return claims

    def fetch_user(self, token: str) -> dict:
        """Fetch the trusted Supabase user record for email confirmation state."""
        request = Request(
            f"{self.settings.supabase_url}/auth/v1/user",
            headers={
                "Accept": "application/json",
                "apikey": self.settings.supabase_publishable_key,
                "Authorization": f"Bearer {token}",
                "User-Agent": "cv-analyzer-auth-user-verification/1",
            },
            method="GET",
        )
        try:
            with self.opener(request, timeout=self.settings.supabase_auth_timeout_seconds) as response:
                if response.status != 200:
                    raise SupabaseAuthError("auth_user_unavailable")
                body = json.loads(response.read().decode("utf-8"))
        except SupabaseAuthError:
            raise
        except (HTTPError, URLError, TimeoutError, OSError, ValueError, TypeError) as exc:
            raise SupabaseAuthError("auth_user_unavailable") from exc
        if not isinstance(body, dict) or not body.get("id") or not body.get("email"):
            raise SupabaseAuthError("invalid_auth_user_response")
        return body

    @staticmethod
    def _validate_user_claims(claims: dict, *, require_issuer_audience: bool = True) -> None:
        if claims.get("role") != "authenticated" or claims.get("is_anonymous") is True:
            raise SupabaseAuthError("not_authenticated_user")
        if not claims.get("sub"):
            raise SupabaseAuthError("missing_subject")
        if require_issuer_audience and (not claims.get("iss") or not claims.get("aud")):
            raise SupabaseAuthError("missing_issuer_or_audience")


@lru_cache(maxsize=4)
def get_supabase_verifier(jwks_url: str, issuer: str, audience: str, project_url: str, publishable_key: str, timeout: int) -> SupabaseTokenVerifier:
    settings = get_settings()
    configured = settings.model_copy(update={"supabase_jwks_url": jwks_url, "supabase_issuer": issuer, "supabase_jwt_audience": audience, "supabase_url": project_url, "supabase_publishable_key": publishable_key, "supabase_auth_timeout_seconds": timeout})
    return SupabaseTokenVerifier(configured)
