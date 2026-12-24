from pathlib import Path


REGISTER_ROUTE = Path(__file__).parents[1] / "frontend" / "src" / "app" / "api" / "auth" / "register" / "route.ts"
CONFIRM_ROUTE = Path(__file__).parents[1] / "frontend" / "src" / "app" / "auth" / "confirm" / "route.ts"
LOGIN_ROUTE = REGISTER_ROUTE.parent.parent / "login" / "route.ts"
EMAIL_SESSION_ROUTE = Path(__file__).parents[1] / "frontend" / "src" / "app" / "api" / "auth" / "email-session" / "route.ts"
COOKIE_HELPER = Path(__file__).parents[1] / "frontend" / "src" / "lib" / "server" / "cookies.ts"
BACKEND_ROUTE = Path(__file__).parents[1] / "app" / "api" / "routes" / "auth.py"
RECOVERY_SCRIPT = Path(__file__).parents[1] / "scripts" / "recover_supabase_registration.py"


def test_supabase_registration_supports_employer_and_signed_intent():
    source = REGISTER_ROUTE.read_text(encoding="utf-8")
    assert "Cloud self-registration is limited to candidate accounts" not in source
    assert "/api/v1/auth/registration-intent" in source
    assert "redirect.searchParams.set(\"registration_proof\"" in source
    assert "registration_proof: intentBody.registration_proof" in source


def test_confirmation_forwards_registration_intent_to_verified_backend():
    source = CONFIRM_ROUTE.read_text(encoding="utf-8")
    assert "registration_proof" in source
    assert "Content-Type\": \"application/json\"" in source
    assert "registration_proof: registrationProof" in source
    assert 'mappedBody.role === "employer" ? "/employer"' in source
    assert 'mappedBody.role === "candidate" ? "/candidate"' in source


def test_registration_proof_has_server_only_cookie_fallback():
    register_source = REGISTER_ROUTE.read_text(encoding="utf-8")
    confirm_source = CONFIRM_ROUTE.read_text(encoding="utf-8")
    login_source = LOGIN_ROUTE.read_text(encoding="utf-8")
    assert "setRegistrationProofCookie" in register_source
    assert "cookieRegistrationProof" in confirm_source
    assert "registrationProof" in login_source
    assert "clearRegistrationProofCookie" in register_source
    assert "clearRegistrationProofCookie" in confirm_source
    assert "clearRegistrationProofCookie" in login_source


def test_fragment_email_session_forwards_and_clears_registration_proof():
    source = EMAIL_SESSION_ROUTE.read_text(encoding="utf-8")
    assert "registrationProof" in source
    assert "registration_proof: registrationProof" in source
    assert "clearRegistrationProofCookie" in source


def test_registration_proof_cookie_is_short_lived_and_http_only():
    source = COOKIE_HELPER.read_text(encoding="utf-8")
    assert "REGISTRATION_PROOF_COOKIE" in source
    assert "maxAge: REGISTRATION_PROOF_MAX_AGE" in source
    assert "httpOnly: true" in source
    assert "sameSite: \"lax\"" in source
    assert "path: \"/\"" in source


def test_missing_proof_is_not_reported_as_unconfirmed_email():
    source = BACKEND_ROUTE.read_text(encoding="utf-8")
    assert "Your email is confirmed, but application registration setup is incomplete." in source
    assert "Complete the email confirmation link from the registration email before signing in." not in source


def test_existing_confirmed_registration_recovery_is_subject_bound():
    source = RECOVERY_SCRIPT.read_text(encoding="utf-8")
    assert "getpass.getpass" in source
    assert "email_confirmed_at" in source
    assert "trusted_user.get(\"id\"" in source
    assert "registration-intent" in source
    assert "oauth/email" in source
    assert "role\": args.role" in source
    assert "trusted_user.get(\"email\"" in source
    assert "credentials_printed=false" in source
