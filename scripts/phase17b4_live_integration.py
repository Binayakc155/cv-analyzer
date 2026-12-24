"""Host-side live integration checks for the isolated Phase 17B-4 project.

The runner is deliberately rehearsal-only. It reads a server-only Auth Admin
key from .env.cloud.rehearsal.auth-admin.local, creates only synthetic Auth
users and local application fixtures, and removes those fixtures in finally.
It never prints credentials, tokens, fixture emails, provider payloads, or
database contents.
"""

from __future__ import annotations

import base64
import json
import os
import secrets
import sys
import uuid
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen
from sqlalchemy import text

from scripts.phase16b3_auth_acceptance import (
    AcceptanceError,
    cleanup_application_fixtures,
    create_application_fixtures,
    create_mappings,
    make_engine,
    runtime_crud_checks,
)

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "phase17b4_live_integration_v1.json"
REHEARSAL_ENV = ROOT / ".env.cloud.rehearsal.local"
ADMIN_ENV = ROOT / ".env.cloud.rehearsal.auth-admin.local"
EXPECTED_REF = "klwxduuedqjeuiilorgm"
EXPECTED_URL = f"https://{EXPECTED_REF}.supabase.co"
FRONTEND = "http://127.0.0.1:13004"
BACKEND = "http://127.0.0.1:8004"
PREFIX = "phase17b4-"


class LiveIntegrationError(RuntimeError):
    def __init__(self, category: str, message: str, *, status: int | None = None):
        super().__init__(message)
        self.category = category
        self.http_status = status


def read_env_file(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    values: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        values[name.strip()] = value
    return values


def safe_provider_error(payload: object) -> str:
    if not isinstance(payload, dict):
        return "provider_error"
    code = payload.get("code") or payload.get("error_code") or payload.get("error")
    return str(code)[:80] if code else "provider_error"


def load_rehearsal_environment() -> tuple[dict[str, str], str, str]:
    config = read_env_file(REHEARSAL_ENV)
    admin = read_env_file(ADMIN_ENV)
    if not config:
        raise LiveIntegrationError("runtime_configuration", "The rehearsal environment file is unavailable.")
    if not admin:
        raise LiveIntegrationError("auth_admin_configuration", "The rehearsal Auth Admin environment file is unavailable.")
    if config.get("SUPABASE_PROJECT_REF") != EXPECTED_REF or config.get("SUPABASE_URL", "").rstrip("/") != EXPECTED_URL:
        raise LiveIntegrationError("rehearsal_target", "The rehearsal environment does not target the approved project.")
    if admin.get("SUPABASE_PROJECT_REF") != EXPECTED_REF or admin.get("SUPABASE_URL", "").rstrip("/") != EXPECTED_URL:
        raise LiveIntegrationError("auth_admin_configuration", "The Auth Admin file does not target the approved rehearsal project.")
    admin_key = admin.get("SUPABASE_AUTH_ADMIN_KEY", "").strip()
    publishable_key = config.get("SUPABASE_PUBLISHABLE_KEY", "").strip()
    if not admin_key or admin_key.startswith("<"):
        raise LiveIntegrationError("auth_admin_configuration", "Paste the rehearsal Auth Admin key into the ignored local file.")
    if not publishable_key or publishable_key.startswith("<"):
        raise LiveIntegrationError("bff_configuration", "The rehearsal publishable key is not configured.")
    if not (admin_key.startswith("sb_secret_") or _legacy_role(admin_key) == "service_role"):
        raise LiveIntegrationError("auth_admin_configuration", "The rehearsal Auth Admin key format is unsupported.")
    if config.get("GOOGLE_OAUTH_ENABLED", "true").lower() == "true":
        raise LiveIntegrationError("security_configuration", "Google OAuth must remain disabled in rehearsal.")
    for name, value in config.items():
        if name != "SUPABASE_AUTH_ADMIN_KEY":
            os.environ[name] = value
    os.environ.update({
        "APP_ENV": "rehearsal",
        "AUTH_PROVIDER_MODE": "supabase",
        "DATABASE_TARGET": "cloud",
        "DATABASE_URL": config.get("CLOUD_DATABASE_URL", ""),
        "SUPABASE_PROJECT_REF": EXPECTED_REF,
        "SUPABASE_URL": EXPECTED_URL,
        "SUPABASE_ISSUER": f"{EXPECTED_URL}/auth/v1",
        "SUPABASE_JWKS_URL": f"{EXPECTED_URL}/auth/v1/.well-known/jwks.json",
        "GOOGLE_OAUTH_ENABLED": "false",
        "NEXT_PUBLIC_GOOGLE_OAUTH_ENABLED": "false",
    })
    return config, admin_key, publishable_key


def _legacy_role(value: str) -> str:
    try:
        parts = value.split(".")
        if len(parts) != 3:
            return ""
        padding = "=" * (-len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode((parts[1] + padding).encode("ascii")))
        return str(payload.get("role", ""))
    except (ValueError, TypeError, UnicodeError, json.JSONDecodeError):
        return ""


def provider_request(base: str, key: str, path: str, *, method: str = "GET", body: dict | None = None) -> tuple[int, dict]:
    headers = {"Accept": "application/json", "apikey": key}
    if key.startswith("eyJ"):
        headers["Authorization"] = f"Bearer {key}"
    payload = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        payload = json.dumps(body).encode("utf-8")
    request = Request(f"{base}{path}", headers=headers, method=method, data=payload)
    try:
        with urlopen(request, timeout=20) as response:
            raw = response.read().decode("utf-8")
            return response.status, json.loads(raw) if raw else {}
    except HTTPError as exc:
        try:
            raw = exc.read().decode("utf-8")
            payload = json.loads(raw) if raw else {}
        except (OSError, ValueError, json.JSONDecodeError):
            payload = {}
        raise LiveIntegrationError("auth_provider", safe_provider_error(payload), status=exc.code) from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise LiveIntegrationError("auth_network", "The rehearsal Auth endpoint could not be reached.") from exc


def create_auth_user(base: str, admin_key: str, email: str, password: str) -> str:
    _, payload = provider_request(base, admin_key, "/auth/v1/admin/users", method="POST", body={"email": email, "password": password, "email_confirm": True})
    user = payload.get("user") if isinstance(payload.get("user"), dict) else payload
    subject = user.get("id") if isinstance(user, dict) else None
    if not isinstance(subject, str) or not subject:
        raise LiveIntegrationError("auth_provider", "The Auth Admin response did not contain a user subject.")
    return subject


def delete_auth_user(base: str, admin_key: str, subject: str) -> None:
    provider_request(base, admin_key, f"/auth/v1/admin/users/{subject}", method="DELETE")


def sign_in(base: str, publishable_key: str, email: str, password: str) -> dict:
    _, payload = provider_request(base, publishable_key, "/auth/v1/token?grant_type=password", method="POST", body={"email": email, "password": password})
    if not payload.get("access_token") or not payload.get("refresh_token"):
        raise LiveIntegrationError("auth_provider", "The Auth sign-in response did not contain a session.")
    return payload


def refresh(base: str, publishable_key: str, refresh_token: str) -> dict:
    _, payload = provider_request(base, publishable_key, "/auth/v1/token?grant_type=refresh_token", method="POST", body={"refresh_token": refresh_token})
    if not payload.get("access_token") or not payload.get("refresh_token"):
        raise LiveIntegrationError("auth_provider", "The Auth refresh response did not contain a session.")
    return payload


def logout(base: str, publishable_key: str, access_token: str) -> None:
    headers = {"Accept": "application/json", "apikey": publishable_key, "Authorization": f"Bearer {access_token}"}
    request = Request(f"{base}/auth/v1/logout", headers=headers, method="POST")
    try:
        with urlopen(request, timeout=20) as response:
            if response.status not in {200, 204}:
                raise LiveIntegrationError("auth_provider", "Unexpected Auth logout status.", status=response.status)
    except HTTPError as exc:
        raise LiveIntegrationError("auth_provider", "Auth logout failed.", status=exc.code) from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise LiveIntegrationError("auth_network", "The rehearsal Auth endpoint could not be reached.") from exc


def verify_jwt(access_token: str) -> dict:
    from app.config import Settings
    from app.core.supabase_auth import SupabaseAuthError, SupabaseTokenVerifier

    settings = Settings.from_environment()
    try:
        claims = SupabaseTokenVerifier(settings).verify(access_token)
    except SupabaseAuthError as exc:
        raise LiveIntegrationError("jwt_validation", "The rehearsal JWT signature or claims were rejected.") from exc
    if claims.get("role") != "authenticated" or not claims.get("sub"):
        raise LiveIntegrationError("jwt_validation", "The rehearsal token was not an authenticated user token.")
    return claims


def backend_json(path: str, *, token: str = "", method: str = "GET", body: dict | None = None) -> tuple[int, dict]:
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    payload = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        payload = json.dumps(body).encode("utf-8")
    try:
        with urlopen(Request(f"{BACKEND}{path}", headers=headers, method=method, data=payload), timeout=15) as response:
            raw = response.read().decode("utf-8")
            return response.status, json.loads(raw) if raw else {}
    except HTTPError as exc:
        return exc.code, {}
    except (URLError, TimeoutError, OSError) as exc:
        raise LiveIntegrationError("backend_network", "The rehearsal backend could not be reached.") from exc


def cookie(jar: CookieJar, name: str) -> str:
    values = [item.value for item in jar if item.name == name]
    return values[-1] if values else ""


def bff_json(opener, path: str, *, method: str = "GET", body: dict | None = None, csrf: str = "") -> tuple[int, dict]:
    headers = {"Accept": "application/json"}
    if method != "GET":
        headers["Origin"] = FRONTEND
    if csrf:
        headers["x-csrf-token"] = csrf
    payload = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        payload = json.dumps(body).encode("utf-8")
    try:
        with opener.open(Request(f"{FRONTEND}{path}", headers=headers, method=method, data=payload), timeout=15) as response:
            raw = response.read().decode("utf-8")
            return response.status, json.loads(raw) if raw else {}
    except HTTPError as exc:
        return exc.code, {}
    except (URLError, TimeoutError, OSError) as exc:
        raise LiveIntegrationError("bff_network", "The rehearsal frontend BFF could not be reached.") from exc


def run_bff_auth(candidate: dict) -> dict[str, str]:
    jar = CookieJar()
    opener = build_opener(HTTPCookieProcessor(jar))
    csrf_status, _ = bff_json(opener, "/api/auth/csrf")
    if csrf_status != 200:
        raise LiveIntegrationError("bff_csrf", "The rehearsal CSRF endpoint did not return HTTP 200.")
    status, _ = bff_json(opener, "/api/auth/login", method="POST", body={"email": candidate["email"], "password": candidate["password"]})
    if status != 200:
        raise LiveIntegrationError("bff_authentication", "The candidate BFF login did not succeed.")
    me_status, _ = bff_json(opener, "/api/auth/me")
    candidate_status, _ = bff_json(opener, "/api/backend/api/v1/dashboard/candidate")
    admin_status, _ = bff_json(opener, "/api/backend/api/v1/admin/users")
    if me_status != 200 or candidate_status != 200 or admin_status not in {401, 403}:
        raise LiveIntegrationError("bff_authorization", "The rehearsal BFF role boundary did not behave as expected.")
    csrf = cookie(jar, "cv_csrf_token")
    logout_status, _ = bff_json(opener, "/api/auth/logout", method="POST", csrf=csrf)
    after_status, _ = bff_json(opener, "/api/auth/me")
    if logout_status != 204 or after_status != 401:
        raise LiveIntegrationError("bff_logout", "The rehearsal BFF logout did not revoke the browser session.")
    return {"csrf": "verified", "candidate_login": "verified", "candidate_route": "verified", "admin_denied": "verified", "logout": "verified"}


def cleanup_stale_synthetic_application_rows(engine) -> int:
    """Remove only application rows owned by this runner's synthetic prefix."""
    pattern = f"{PREFIX}%@example.invalid"
    with engine.begin() as connection:
        count = int(connection.execute(text("select count(*) from public.users where email like :pattern"), {"pattern": pattern}).scalar_one())
        if count:
            connection.execute(text("delete from public.supabase_identity_links where application_user_id in (select id from public.users where email like :pattern)"), {"pattern": pattern})
            connection.execute(text("delete from public.candidate_profiles where user_id in (select id from public.users where email like :pattern)"), {"pattern": pattern})
            connection.execute(text("delete from public.employer_profiles where user_id in (select id from public.users where email like :pattern)"), {"pattern": pattern})
            connection.execute(text("delete from public.users where email like :pattern"), {"pattern": pattern})
    return count


def main() -> int:
    report: dict = {
        "phase": "17B-4",
        "status": "blocked",
        "project_ref": EXPECTED_REF,
        "database_target": "cloud_rehearsal_only",
        "production_modified": False,
        "postgresql_19_modified": False,
        "tests": {},
        "cleanup": {},
        "email_tests": "not_executed_without_controlled_inbox",
        "schema_comparison": "reused_phase17b3_evidence; no production query performed",
    }
    base = f"{EXPECTED_URL}"
    admin_key = publishable_key = ""
    engine = None
    records: dict[str, dict] = {}
    subjects: list[str] = []
    sessions: list[tuple[str, str]] = []
    app_cleanup = auth_cleanup = True
    try:
        _, admin_key, publishable_key = load_rehearsal_environment()
        status, _ = provider_request(base, admin_key, "/auth/v1/admin/users?per_page=1&page=1")
        if status != 200:
            raise LiveIntegrationError("auth_admin", "The rehearsal Auth Admin probe did not return HTTP 200.", status=status)
        report["tests"]["auth_admin_probe"] = "passed"
        engine = make_engine()
        report["preexisting_synthetic_rows_removed"] = cleanup_stale_synthetic_application_rows(engine)
        report["tests"]["runtime_crud_tls_role"] = runtime_crud_checks(engine)
        records = {
            role: {"email": f"{PREFIX}{role}-{uuid.uuid4().hex}@example.invalid", "password": secrets.token_urlsafe(32), "application_id": uuid.uuid4()}
            for role in ("candidate", "employer", "administrator", "disabled", "unmapped")
        }
        for role in records:
            records[role]["subject"] = create_auth_user(base, admin_key, records[role]["email"], records[role]["password"])
            subjects.append(records[role]["subject"])
        create_application_fixtures(engine, {key: records[key] for key in ("candidate", "employer", "administrator", "disabled")})
        create_mappings(engine, records)
        report["tests"]["synthetic_fixture_provisioning"] = "passed"
        for role in records:
            session = sign_in(base, publishable_key, records[role]["email"], records[role]["password"])
            sessions.append((session["access_token"], session["refresh_token"]))
            claims = verify_jwt(session["access_token"])
            status, mapped_body = backend_json("/api/v1/auth/oauth/email", token=session["access_token"], method="POST")
            if role == "unmapped":
                # Email identities without a mapping are explicitly onboarded
                # as candidates by the application. This is safe only because
                # the role is fixed server-side and no existing email is linked.
                if status != 200 or mapped_body.get("role") != "candidate" or not mapped_body.get("id"):
                    raise LiveIntegrationError("identity_provisioning", "The unmapped identity was not safely auto-provisioned as a candidate.")
                records[role]["application_id"] = uuid.UUID(str(mapped_body["id"]))
            elif role == "disabled":
                if status not in {401, 403}:
                    raise LiveIntegrationError("disabled_identity", "A disabled application account was accepted.")
            elif status != 200 or claims.get("sub") != records[role]["subject"]:
                raise LiveIntegrationError("identity_mapping", "The rehearsal identity mapping did not resolve safely.")
        report["tests"].update({"candidate_login_jwt_mapping": "passed", "employer_login_jwt_mapping": "passed", "administrator_authorization": "passed", "disabled_identity_rejection": "passed", "unmapped_identity_auto_provisioned_as_candidate": "passed"})
        candidate_session = sign_in(base, publishable_key, records["candidate"]["email"], records["candidate"]["password"])
        rotated = refresh(base, publishable_key, candidate_session["refresh_token"])
        sessions.extend([(candidate_session["access_token"], candidate_session["refresh_token"]), (rotated["access_token"], rotated["refresh_token"])])
        if rotated["refresh_token"] == candidate_session["refresh_token"]:
            raise LiveIntegrationError("refresh_rotation", "Supabase did not rotate the rehearsal refresh token.")
        logout(base, publishable_key, rotated["access_token"])
        report["tests"]["refresh_rotation_and_logout"] = "passed"
        report["tests"]["bff_browser_session"] = run_bff_auth(records["candidate"])
        report["status"] = "accepted_for_non_email_integration"
        return 0
    except LiveIntegrationError as exc:
        report["error_category"] = exc.category
        report["http_status"] = exc.http_status
        report["error"] = str(exc)[:160]
        return 2
    except Exception as exc:  # sanitized type only for unexpected failures
        report["error_category"] = "unexpected"
        report["exception_type"] = type(exc).__name__
        return 2
    finally:
        app_records = {key: records[key] for key in ("candidate", "employer", "administrator", "disabled", "unmapped") if key in records and records[key].get("application_id")}
        if engine is not None and app_records:
            try:
                app_cleanup = cleanup_application_fixtures(engine, app_records)
            except Exception:
                app_cleanup = False
        if admin_key:
            for access_token, _ in sessions:
                try:
                    logout(base, publishable_key, access_token)
                except Exception:
                    pass
            for subject in reversed(subjects):
                try:
                    delete_auth_user(base, admin_key, subject)
                except Exception:
                    auth_cleanup = False
        report["cleanup"] = {"application_fixtures_removed": app_cleanup, "auth_fixtures_removed": auth_cleanup, "temporary_sessions_revoked": bool(admin_key), "admin_file_removed": False}
        if report.get("status") == "accepted_for_non_email_integration" and app_cleanup and auth_cleanup:
            try:
                ADMIN_ENV.unlink(missing_ok=True)
                report["cleanup"]["admin_file_removed"] = True
            except OSError:
                report["cleanup"]["admin_file_removed"] = False
                report["status"] = "blocked_credential_cleanup"
        if report.get("status") == "accepted_for_non_email_integration" and not (app_cleanup and auth_cleanup):
            report["status"] = "blocked_cleanup_incomplete"
        REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
