from pathlib import Path


LOGIN_ROUTE = Path(__file__).parents[1] / "frontend" / "src" / "app" / "api" / "auth" / "login" / "route.ts"


def test_supabase_login_resolves_verified_identity_before_session_response():
    source = LOGIN_ROUTE.read_text(encoding="utf-8")
    onboarding = source.index('/api/v1/auth/oauth/email')
    session_read = source.index('/api/v1/auth/me')
    assert onboarding < session_read
    assert "Authorization: `Bearer ${tokens.access_token}`" in source
    assert "setSessionCookies(response, tokens.access_token, tokens.refresh_token" in source

