from pathlib import Path


ROOT = Path(__file__).parents[1]
CHANGE_ROUTE = ROOT / "frontend/src/app/api/auth/change-password/route.ts"
LOGOUT_ALL_ROUTE = ROOT / "frontend/src/app/api/auth/logout-all/route.ts"
SUPABASE_AUTH = ROOT / "frontend/src/lib/server/supabase-auth.ts"


def test_supabase_password_change_uses_provider_identity_and_current_password():
    source = CHANGE_ROUTE.read_text(encoding="utf-8")
    assert "isSupabaseAuthMode()" in source
    assert "supabasePasswordSignIn" in source
    assert "supabaseGetUser" in source
    assert "supabaseUpdatePassword(verification.access_token, payload.new_password, payload.current_password)" in source
    assert "clearSessionCookies" in source
    assert "backendRequest(\"/api/v1/auth/change-password\"" in source


def test_supabase_logout_all_uses_provider_global_logout_path():
    source = LOGOUT_ALL_ROUTE.read_text(encoding="utf-8")
    assert "isSupabaseAuthMode()" in source
    assert "supabaseSignOut(access)" in source
    assert "clearSessionCookies" in source


def test_provider_reports_invalid_request_separately_from_expired_session():
    source = SUPABASE_AUTH.read_text(encoding="utf-8")
    assert '"invalid_request"' in source
    assert 'response.status === 400' in source
    assert 'response.status === 401 || response.status === 403' in source
    assert "Supabase rejected the password update" in source
