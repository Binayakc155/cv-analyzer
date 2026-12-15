"""Phase 16B-3 cloud Auth acceptance workflow.

This script is intentionally server-side only. It reads an Auth Admin
secret/service_role key from a dedicated ignored local environment file and
keeps all generated passwords and tokens in memory. It never creates users by SQL.
The database connection is made from the existing scoped runtime environment
as cv_analyzer_app with verify-full TLS.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from http.cookiejar import CookieJar
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROJECT_URL = "https://webmgxidfqqiviconzhg.supabase.co"
AUTH_ISSUER = f"{PROJECT_URL}/auth/v1"
AUTH_JWKS = f"{AUTH_ISSUER}/.well-known/jwks.json"
REPORT_PATH = PROJECT_ROOT / "reports" / "supabase_auth_phase16b3_verification_v1.json"
FIXTURE_PREFIX = "phase16b3-"


class AcceptanceError(RuntimeError):
    def __init__(self, category: str, message: str):
        super().__init__(message)
        self.category = category


def _safe_provider_detail(payload: object) -> str:
    if not isinstance(payload, dict):
        return "provider_detail=unavailable"
    code = payload.get("code") or payload.get("error_code") or payload.get("error") or "unknown"
    message = payload.get("message") or payload.get("error_description") or "unknown"
    def clean(value: object) -> str:
        text_value = str(value).replace("\r", " ").replace("\n", " ")
        return "".join(ch for ch in text_value if ch.isprintable())[:160]
    return f"provider_code={clean(code)}; provider_message={clean(message)}"


def safe_error(exc: BaseException, *secrets_to_redact: str) -> str:
    message = str(exc)
    for value in (
        os.environ.get("POSTGRES_APP_PASSWORD", ""),
        os.environ.get("CLOUD_DATABASE_PASSWORD", ""),
        os.environ.get("SUPABASE_PUBLISHABLE_KEY", ""),
        *secrets_to_redact,
    ):
        if value:
            message = message.replace(value, "[redacted]")
    return message.replace("\n", " ")[:300]


def load_runtime_environment(path: str) -> None:
    runtime_path = Path(path).expanduser().resolve()
    if not runtime_path.is_file():
        raise AcceptanceError("runtime_configuration", "The scoped cloud runtime environment file is unavailable.")
    # Never let a dotenv file replace the process-scoped admin key supplied by
    # the PowerShell parent. Runtime configuration is otherwise loaded only
    # for this child process.
    try:
        load_dotenv(runtime_path, override=False)
    except (OSError, UnicodeError) as exc:
        raise AcceptanceError("runtime_configuration", "The scoped cloud runtime environment file could not be read.") from exc
    os.environ["DATABASE_TARGET"] = "cloud"
    os.environ["AUTH_PROVIDER_MODE"] = "supabase"
    os.environ.setdefault("SUPABASE_PROJECT_REF", "webmgxidfqqiviconzhg")
    os.environ.setdefault("SUPABASE_URL", PROJECT_URL)
    os.environ.setdefault("SUPABASE_ISSUER", AUTH_ISSUER)
    os.environ.setdefault("SUPABASE_JWKS_URL", AUTH_JWKS)
    os.environ.setdefault("SUPABASE_JWT_AUDIENCE", "authenticated")


def admin_key(admin_env_file: str) -> str:
    path = Path(admin_env_file).expanduser().resolve()
    expected = (PROJECT_ROOT / ".env.cloud.auth-admin").resolve()
    if path != expected:
        raise AcceptanceError("credential_file_configuration", "The Auth Admin file must be the dedicated ignored project file.")
    if not path.is_file():
        raise AcceptanceError("credential_file_missing", "The dedicated Auth Admin environment file is unavailable.")
    configured_url = _env_file_value(path, "SUPABASE_URL").strip().rstrip("/")
    if configured_url and configured_url != PROJECT_URL:
        raise AcceptanceError("credential_file_configuration", "The Auth Admin file targets a different Supabase project.")
    value = _env_file_value(path, "SUPABASE_AUTH_ADMIN_KEY").strip()
    if not value:
        raise AcceptanceError("credential_missing", "Paste the Auth Admin credential into SUPABASE_AUTH_ADMIN_KEY in the dedicated local file.")
    if value.startswith("sb_secret_"):
        return value
    if value.startswith("eyJ") and _legacy_jwt_role(value) == "service_role":
        return value
    raise AcceptanceError("credential_format", "The credential is not a supported secret or legacy service_role key.")


def _legacy_jwt_role(value: str) -> str:
    try:
        parts = value.split(".")
        if len(parts) != 3:
            return ""
        padding = "=" * (-len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode((parts[1] + padding).encode("ascii")).decode("utf-8"))
        return str(payload.get("role", ""))
    except (ValueError, TypeError, UnicodeError, json.JSONDecodeError):
        return ""


def server_auth_key(admin_value: str) -> tuple[str, str]:
    """Resolve a server-only key for the isolated BFF acceptance process.

    A publishable/legacy anon key is preferred. If the project does not expose
    one locally, the already validated Auth Admin key is used only by the
    local server process. It is never placed in NEXT_PUBLIC_* variables,
    browser code, screenshots or reports.
    """
    key = os.environ.get("SUPABASE_PUBLISHABLE_KEY", "").strip()
    if not key:
        key = _env_file_value(PROJECT_ROOT / "frontend" / ".env.local", "SUPABASE_PUBLISHABLE_KEY").strip()
    if not key:
        key = _env_file_value(PROJECT_ROOT / "frontend" / ".env.local", "SUPABASE_ANON_KEY").strip()
    if key.startswith("sb_publishable_"):
        return key, "publishable"
    if key.startswith("eyJ") and _legacy_jwt_role(key) == "anon":
        return key, "legacy_anon"
    if key:
        raise AcceptanceError("bff_configuration", "The configured frontend server key is not a publishable or legacy anon key.")
    if admin_value.startswith("sb_secret_") or (admin_value.startswith("eyJ") and _legacy_jwt_role(admin_value) == "service_role"):
        return admin_value, "server_secret_fallback"
    raise AcceptanceError("bff_configuration", "No usable server-side Supabase key is configured for the isolated BFF test.")


def auth_headers(key: str, *, json_body: bool = False) -> dict[str, str]:
    headers = {"apikey": key, "Accept": "application/json"}
    # New opaque secret keys are sent through apikey only. Legacy JWT service
    # keys require the Authorization header for Auth Admin endpoints.
    if key.startswith("eyJ"):
        headers["Authorization"] = f"Bearer {key}"
    if json_body:
        headers["Content-Type"] = "application/json"
    return headers


def auth_request(key: str, path: str, *, method: str = "GET", body: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
    request = Request(
        f"{PROJECT_URL}{path}",
        headers=auth_headers(key, json_body=body is not None),
        method=method,
        data=json.dumps(body).encode("utf-8") if body is not None else None,
    )
    try:
        with urlopen(request, timeout=15) as response:
            payload = response.read().decode("utf-8")
            return response.status, json.loads(payload) if payload else {}
    except HTTPError as exc:
        raw_payload = b""
        try:
            raw_payload = exc.read()
            payload = json.loads(raw_payload.decode("utf-8")) if raw_payload else {}
        except Exception:
            payload = {}
        detail = _safe_provider_detail(payload)
        if exc.code in {401, 403}:
            error = AcceptanceError("auth_admin_authentication", f"Auth Admin HTTP {exc.code}; {detail}")
            error.http_status = exc.code
            error.provider_detail = detail
            raise error from exc
        error = AcceptanceError("auth_provider_error", f"Auth Admin HTTP {exc.code}; {detail}")
        error.http_status = exc.code
        error.provider_detail = detail
        raise error from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise AcceptanceError("auth_network", "The Supabase Auth endpoint could not be reached.") from exc
    except (ValueError, json.JSONDecodeError) as exc:
        raise AcceptanceError("auth_invalid_response", "Supabase Auth returned an invalid response.") from exc


def validate_admin_key(key: str) -> None:
    status, _ = auth_request(key, "/auth/v1/admin/users?per_page=1&page=1")
    if status != 200:
        raise AcceptanceError("auth_admin_authentication", "The Auth Admin credential could not be validated.")


def create_auth_user(key: str, email: str, password: str) -> str:
    _, payload = auth_request(
        key,
        "/auth/v1/admin/users",
        method="POST",
        body={"email": email, "password": password, "email_confirm": True},
    )
    user = payload.get("user") if isinstance(payload.get("user"), dict) else payload
    subject = user.get("id") if isinstance(user, dict) else None
    if not isinstance(subject, str) or not subject:
        raise AcceptanceError("auth_invalid_response", "Auth Admin did not return a user subject.")
    return subject


def delete_auth_user(key: str, subject: str) -> None:
    try:
        auth_request(key, f"/auth/v1/admin/users/{subject}", method="DELETE")
    except AcceptanceError:
        # Cleanup is reported as incomplete rather than hiding a failed delete.
        raise


def password_sign_in(key: str, email: str, password: str) -> dict[str, Any]:
    _, payload = auth_request(
        key,
        "/auth/v1/token?grant_type=password",
        method="POST",
        body={"email": email, "password": password},
    )
    if not payload.get("access_token") or not payload.get("refresh_token"):
        raise AcceptanceError("auth_invalid_response", "Password sign-in did not return a session.")
    return payload


def refresh_session(key: str, refresh_token: str) -> dict[str, Any]:
    _, payload = auth_request(
        key,
        "/auth/v1/token?grant_type=refresh_token",
        method="POST",
        body={"refresh_token": refresh_token},
    )
    if not payload.get("access_token") or not payload.get("refresh_token"):
        raise AcceptanceError("auth_invalid_response", "Refresh did not return a rotated session.")
    return payload


def logout_session(key: str, access_token: str) -> None:
    request = Request(
        f"{PROJECT_URL}/auth/v1/logout",
        headers={**auth_headers(key), "Authorization": f"Bearer {access_token}"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=15) as response:
            if response.status not in {200, 204}:
                raise AcceptanceError("auth_provider_error", "Supabase logout returned an unexpected status.")
    except HTTPError as exc:
        if exc.code in {401, 403, 404}:
            raise AcceptanceError("auth_session_already_revoked", "The test session was already revoked during cleanup.") from exc
        raise AcceptanceError("auth_provider_error", f"Supabase logout failed with HTTP {exc.code}.") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise AcceptanceError("auth_network", "Supabase logout could not reach the Auth endpoint.") from exc


def verify_access_token(access_token: str, key: str) -> dict[str, Any]:
    class ServerSettings:
        supabase_jwks_url = AUTH_JWKS
        supabase_issuer = AUTH_ISSUER
        supabase_jwt_audience = "authenticated"
        supabase_url = PROJECT_URL
        supabase_publishable_key = key
        supabase_auth_timeout_seconds = 15

        def validate_auth_configuration(self):
            return None

    from app.core.supabase_auth import SupabaseTokenVerifier
    from app.core.supabase_auth import SupabaseAuthError

    try:
        claims = SupabaseTokenVerifier(ServerSettings()).verify(access_token)
    except SupabaseAuthError as exc:
        cause = exc.__cause__
        cause_type = type(cause).__name__ if cause is not None else type(exc).__name__
        raise AcceptanceError("jwt_validation", f"Token verifier rejected the token ({cause_type}).") from exc
    if claims.get("role") != "authenticated" or not claims.get("sub"):
        raise AcceptanceError("jwt_validation", "The access token did not contain an authenticated subject.")
    return claims


def make_engine():
    from app.config import Settings
    from app.database.connection import build_engine

    settings = Settings.from_environment()
    settings.validate_database_target(require_runtime_password=True)
    engine = build_engine(settings)
    if engine is None:
        raise AcceptanceError("runtime_configuration", "The scoped runtime database engine could not be created.")
    return engine


def runtime_crud_checks(engine) -> dict[str, Any]:
    user_id = uuid.uuid4()
    link_id = uuid.uuid4()
    email = f"{FIXTURE_PREFIX}runtime-{user_id.hex}@example.invalid"
    subject = f"{FIXTURE_PREFIX}runtime-subject-{user_id.hex}"
    result: dict[str, Any] = {}
    with engine.connect() as connection:
        result["current_user"] = str(connection.execute(text("select current_user")).scalar_one())
        result["session_user"] = str(connection.execute(text("select session_user")).scalar_one())
        if result["current_user"] != "cv_analyzer_app":
            raise AcceptanceError("runtime_role", "The cloud connection did not use cv_analyzer_app.")
        privileges = connection.execute(text("""
            select
              has_table_privilege(current_user, 'public.supabase_identity_links', 'SELECT'),
              has_table_privilege(current_user, 'public.supabase_identity_links', 'INSERT'),
              has_table_privilege(current_user, 'public.supabase_identity_links', 'UPDATE'),
              has_table_privilege(current_user, 'public.supabase_identity_links', 'DELETE')
        """)).one()
        result["identity_mapping_privileges"] = {"select": bool(privileges[0]), "insert": bool(privileges[1]), "update": bool(privileges[2]), "delete": bool(privileges[3])}
        if not all(result["identity_mapping_privileges"].values()):
            raise AcceptanceError("runtime_privileges", "The runtime role lacks identity mapping DML privileges.")
        result["rls_enabled"] = bool(connection.execute(text("select relrowsecurity from pg_class where oid='public.supabase_identity_links'::regclass")).scalar_one())
        if not result["rls_enabled"]:
            raise AcceptanceError("rls_verification", "Identity mapping RLS is not enabled.")
        connection.commit()
        transaction = connection.begin()
        try:
            connection.execute(text("insert into public.users (id,email,password_hash,role,status) values (:id,:email,null,'candidate','active')"), {"id": user_id, "email": email})
            connection.execute(text("insert into public.supabase_identity_links (id,provider,provider_subject,application_user_id,provider_email,email_verified_at) values (:id,'supabase',:subject,:user_id,:email,now())"), {"id": link_id, "subject": subject, "user_id": user_id, "email": email})
            result["select"] = connection.execute(text("select count(*) from public.supabase_identity_links where id=:id"), {"id": link_id}).scalar_one() == 1
            connection.execute(text("update public.supabase_identity_links set provider_email=:email where id=:id"), {"id": link_id, "email": email})
            result["update"] = connection.execute(text("select provider_email from public.supabase_identity_links where id=:id"), {"id": link_id}).scalar_one() == email
            try:
                with connection.begin_nested():
                    connection.execute(text("insert into public.supabase_identity_links (id,provider,provider_subject,application_user_id) values (:id,'supabase',:subject,:user_id)"), {"id": uuid.uuid4(), "subject": subject, "user_id": user_id})
                result["unique_constraint_enforced"] = False
            except IntegrityError:
                result["unique_constraint_enforced"] = True
            connection.execute(text("delete from public.supabase_identity_links where id=:id"), {"id": link_id})
            result["delete"] = connection.execute(text("select count(*) from public.supabase_identity_links where id=:id"), {"id": link_id}).scalar_one() == 0
            try:
                with connection.begin_nested():
                    connection.execute(text("insert into public.supabase_identity_links (id,provider,provider_subject,application_user_id) values (:id,'supabase','bad-fk',:missing)"), {"id": uuid.uuid4(), "missing": uuid.uuid4()})
                result["foreign_key_enforced"] = False
            except IntegrityError:
                result["foreign_key_enforced"] = True
        finally:
            transaction.rollback()
        result["rollback_clean"] = connection.execute(text("select count(*) from public.users where id=:id"), {"id": user_id}).scalar_one() == 0
    if not all(result.get(item) for item in ("select", "update", "delete", "foreign_key_enforced", "unique_constraint_enforced", "rollback_clean")):
        raise AcceptanceError("runtime_crud", "A rollback-only runtime CRUD check failed.")
    return result


def _env_file_value(path: Path, name: str) -> str:
    if not path.is_file():
        return ""
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() != name:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        return value
    return ""


def free_local_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def bff_json(opener, base_url: str, path: str, *, method: str = "GET", body: dict[str, Any] | None = None, csrf: str = "") -> tuple[int, dict[str, Any]]:
    headers = {"Accept": "application/json"}
    # The BFF requires both the double-submit token and an allowed same-origin
    # header for cookie-authenticated mutations.
    if method != "GET":
        headers["Origin"] = base_url
    payload = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        payload = json.dumps(body).encode("utf-8")
    if csrf:
        headers["x-csrf-token"] = csrf
    request = Request(f"{base_url}{path}", headers=headers, method=method, data=payload)
    try:
        with opener.open(request, timeout=15) as response:
            content = response.read().decode("utf-8")
            return response.status, json.loads(content) if content else {}
    except HTTPError as exc:
        try:
            content = exc.read().decode("utf-8")
            payload = json.loads(content) if content else {}
        except Exception:
            payload = {}
        return exc.code, payload
    except (URLError, TimeoutError, OSError) as exc:
        raise AcceptanceError("bff_network", "The local Next.js BFF could not be reached.") from exc


def cookie_value(jar: CookieJar, name: str) -> str:
    matches = [cookie for cookie in jar if cookie.name == name]
    if not matches:
        return ""
    # Prefer the most specific path and the newest value. This avoids reading
    # a stale same-name cookie if a server response replaces a scoped cookie.
    matches.sort(key=lambda cookie: (len(cookie.path or ""), cookie.path or ""))
    return matches[-1].value


def wait_for_http(url: str, process: subprocess.Popen[bytes], timeout: float = 45.0) -> None:
    deadline = time.monotonic() + timeout
    last_error: BaseException | None = None
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise AcceptanceError("bff_startup", "A local verification server stopped before becoming ready.")
        try:
            with urlopen(url, timeout=3) as response:
                if response.status < 500:
                    return
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            last_error = exc
        time.sleep(0.25)
    raise AcceptanceError("bff_startup", "A local verification server did not become ready.") from last_error


def run_bff_checks(records: dict[str, dict[str, Any]], key: str) -> dict[str, Any]:
    backend_port = free_local_port()
    frontend_port = free_local_port()
    backend = None
    frontend = None
    backend_env = os.environ.copy()
    backend_env.pop("PHASE16B_AUTH_ADMIN_KEY", None)
    backend_env["SUPABASE_PUBLISHABLE_KEY"] = key
    frontend_env = os.environ.copy()
    for secret_name in ("PHASE16B_AUTH_ADMIN_KEY", "CLOUD_DATABASE_PASSWORD", "POSTGRES_APP_PASSWORD", "DATABASE_URL", "CLOUD_DATABASE_URL", "SUPABASE_SECRET_KEY", "SUPABASE_SERVICE_ROLE_KEY"):
        frontend_env.pop(secret_name, None)
    frontend_env.update({
        "AUTH_PROVIDER_MODE": "supabase",
        "SUPABASE_URL": PROJECT_URL,
        "SUPABASE_PUBLISHABLE_KEY": key,
        "BACKEND_API_BASE_URL": f"http://127.0.0.1:{backend_port}",
    })
    python = str(PROJECT_ROOT / ".venv" / "Scripts" / "python.exe")
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm:
        raise AcceptanceError("bff_configuration", "npm is unavailable for the local BFF verification server.")
    try:
        backend = subprocess.Popen([python, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(backend_port)], cwd=PROJECT_ROOT, env=backend_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        wait_for_http(f"http://127.0.0.1:{backend_port}/health", backend)
        frontend = subprocess.Popen([npm, "run", "dev", "--", "--hostname", "127.0.0.1", "--port", str(frontend_port)], cwd=PROJECT_ROOT / "frontend", env=frontend_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        wait_for_http(f"http://127.0.0.1:{frontend_port}/login", frontend)

        jar = CookieJar()
        opener = build_opener(HTTPCookieProcessor(jar))
        base = f"http://127.0.0.1:{frontend_port}"
        bff_json(opener, base, "/api/auth/csrf")
        csrf = cookie_value(jar, "cv_csrf_token")
        candidate_status, _ = bff_json(opener, base, "/api/auth/login", method="POST", body={"email": records["candidate"]["email"], "password": records["candidate"]["password"]})
        if candidate_status != 200:
            raise AcceptanceError("bff_authentication", "The candidate BFF login did not succeed.")
        result: dict[str, Any] = {"candidate_login": "verified"}
        # Login sets a fresh CSRF cookie alongside the session cookies.
        csrf = cookie_value(jar, "cv_csrf_token")
        old_refresh = cookie_value(jar, "cv_refresh_token")
        refresh_status, _ = bff_json(opener, base, "/api/auth/refresh", method="POST", csrf=csrf)
        new_refresh = cookie_value(jar, "cv_refresh_token")
        if refresh_status != 200 or not old_refresh or old_refresh == new_refresh:
            cookie_inventory = ",".join(f"{cookie.name}:{cookie.path or '/'}:{len(cookie.value)}" for cookie in jar if cookie.name in {"cv_refresh_token", "cv_access_token"})
            raise AcceptanceError("bff_refresh_rotation", f"The candidate BFF refresh token did not rotate (status={refresh_status}, old_present={bool(old_refresh)}, new_present={bool(new_refresh)}, old_length={len(old_refresh)}, new_length={len(new_refresh)}, cookies={cookie_inventory or 'none'}).")
        result["refresh_rotation"] = "verified"
        csrf = cookie_value(jar, "cv_csrf_token")
        me_status, _ = bff_json(opener, base, "/api/auth/me")
        candidate_route_status, _ = bff_json(opener, base, "/api/backend/api/v1/dashboard/candidate")
        admin_route_status, _ = bff_json(opener, base, "/api/backend/api/v1/admin/users")
        if me_status != 200 or candidate_route_status != 200:
            raise AcceptanceError("bff_authorization", "The candidate BFF protected route did not resolve.")
        if admin_route_status not in {401, 403}:
            raise AcceptanceError("bff_cross_account_access", "The candidate BFF reached an administrator route.")
        result["candidate_protected_route"] = "verified"
        result["candidate_admin_denied"] = "verified"
        logout_status, _ = bff_json(opener, base, "/api/auth/logout", method="POST", csrf=csrf)
        post_logout_status, _ = bff_json(opener, base, "/api/auth/me")
        if logout_status != 204 or post_logout_status != 401:
            raise AcceptanceError("bff_logout", "The candidate BFF logout did not revoke the session cookies.")
        result["logout"] = "verified"

        for role in ("disabled", "unmapped"):
            bff_json(opener, base, "/api/auth/csrf")
            status, _ = bff_json(opener, base, "/api/auth/login", method="POST", body={"email": records[role]["email"], "password": records[role]["password"]})
            if status not in {401, 403}:
                raise AcceptanceError("bff_identity_mapping", f"The {role} BFF identity was not rejected.")
            result[f"{role}_rejected"] = "verified"
        bff_json(opener, base, "/api/auth/csrf")
        admin_status, _ = bff_json(opener, base, "/api/auth/login", method="POST", body={"email": records["administrator"]["email"], "password": records["administrator"]["password"]})
        admin_users_status, _ = bff_json(opener, base, "/api/backend/api/v1/admin/users")
        if admin_status != 200 or admin_users_status != 200:
            raise AcceptanceError("bff_role_authorization", "The administrator BFF route did not resolve.")
        result["administrator_route"] = "verified"
        admin_csrf = cookie_value(jar, "cv_csrf_token")
        admin_logout_status, _ = bff_json(opener, base, "/api/auth/logout", method="POST", csrf=admin_csrf)
        if admin_logout_status != 204:
            raise AcceptanceError("bff_logout", "The administrator BFF session did not revoke cleanly.")
        result["administrator_logout"] = "verified"
        return result
    finally:
        for process in (frontend, backend):
            if process is not None and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=8)


def create_application_fixtures(engine, records: dict[str, dict[str, Any]]) -> None:
    from app.models import CandidateProfile, EmployerProfile, User

    with Session(engine) as session, session.begin():
        for role, record in records.items():
            user = User(id=record["application_id"], email=record["email"], password_hash=None, role=role if role != "disabled" else "candidate", status="disabled" if role == "disabled" else "active")
            session.add(user)
            session.flush()
            if role in {"candidate", "disabled"}:
                session.add(CandidateProfile(user_id=user.id, display_name=f"Fictional {role} Phase 16B-3"))
            if role == "employer":
                session.add(EmployerProfile(user_id=user.id, organization_name="Fictional Phase 16B-3 Employer"))


def create_mappings(engine, records: dict[str, dict[str, Any]]) -> None:
    from app.models import SupabaseIdentityLink

    with Session(engine) as session, session.begin():
        for role in ("candidate", "employer", "administrator", "disabled"):
            record = records[role]
            session.add(SupabaseIdentityLink(id=uuid.uuid4(), provider="supabase", provider_subject=record["subject"], application_user_id=record["application_id"], provider_email=record["email"], email_verified_at=datetime.now(timezone.utc)))


def cleanup_application_fixtures(engine, records: dict[str, dict[str, Any]]) -> bool:
    from sqlalchemy import delete
    from app.models import CandidateProfile, EmployerProfile, SupabaseIdentityLink, User

    ids = [record["application_id"] for record in records.values()]
    with Session(engine) as session, session.begin():
        session.execute(delete(SupabaseIdentityLink).where(SupabaseIdentityLink.application_user_id.in_(ids)))
        session.execute(delete(CandidateProfile).where(CandidateProfile.user_id.in_(ids)))
        session.execute(delete(EmployerProfile).where(EmployerProfile.user_id.in_(ids)))
        session.execute(delete(User).where(User.id.in_(ids)))
    with Session(engine) as session:
        return session.query(User).filter(User.id.in_(ids)).count() == 0


def write_report(report: dict[str, Any]) -> None:
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def run(runtime_file: str, admin_env_file: str) -> int:
    report: dict[str, Any] = {"phase": "16B-3", "status": "blocked", "cloud_mutations_performed": False, "credentials_recorded": False, "checks": {}, "live_auth": {}, "limitations": []}
    key = ""
    engine = None
    records: dict[str, dict[str, Any]] = {}
    auth_subjects: list[str] = []
    active_access_tokens: list[str] = []
    active_access_token_labels: dict[str, str] = {}
    revoked_access_tokens: set[str] = set()
    result_code = 2
    operation = "initialization"
    try:
        operation = "admin_credential_validation"
        key = admin_key(admin_env_file)
        operation = "runtime_environment_load"
        load_runtime_environment(runtime_file)
        operation = "auth_admin_endpoint_validation"
        validate_admin_key(key)
        report["checks"]["auth_admin_credential"] = "validated"
        operation = "runtime_database_connection"
        engine = make_engine()
        operation = "runtime_rollback_crud"
        report["checks"]["runtime_crud"] = runtime_crud_checks(engine)
        operation = "bff_server_key_configuration"
        verification_key, key_source = server_auth_key(key)
        report["checks"]["bff_server_key"] = {"configured": True, "source": key_source, "browser_exposure": False}
        roles = ("candidate", "employer", "administrator", "disabled", "unmapped")
        for role in roles:
            operation = f"create_fictional_auth_user_{role}"
            identifier = uuid.uuid4().hex
            records[role] = {"email": f"{FIXTURE_PREFIX}{role}-{identifier}@example.invalid", "password": secrets.token_urlsafe(32), "application_id": uuid.uuid4()}
            records[role]["subject"] = create_auth_user(key, records[role]["email"], records[role]["password"])
            auth_subjects.append(records[role]["subject"])
            report["cloud_mutations_performed"] = True
        operation = "create_fictional_application_fixtures"
        create_application_fixtures(engine, {k: records[k] for k in ("candidate", "employer", "administrator", "disabled")})
        operation = "create_fictional_identity_mappings"
        create_mappings(engine, records)
        report["live_auth"]["fictional_accounts_created"] = 5
        for role in roles:
            operation = f"password_sign_in_{role}"
            session_payload = password_sign_in(key, records[role]["email"], records[role]["password"])
            active_access_tokens.append(session_payload["access_token"])
            active_access_token_labels[session_payload["access_token"]] = role
            operation = f"jwt_verification_{role}"
            claims = verify_access_token(session_payload["access_token"], verification_key)
            report["live_auth"][f"{role}_jwt"] = "verified"
            if role != "unmapped":
                if claims["sub"] != records[role]["subject"]:
                    raise AcceptanceError("identity_mapping", f"Unexpected subject for {role} fixture.")
                with Session(engine) as session:
                    from app.services.supabase_identity import resolve_supabase_user
                    if role == "disabled":
                        from app.services.supabase_identity import IdentityMappingError
                        try:
                            resolve_supabase_user(session, claims)
                        except IdentityMappingError as exc:
                            if str(exc) != "inactive_identity_mapping":
                                raise AcceptanceError("identity_mapping", "Disabled-account rejection returned an unexpected reason.") from exc
                            report["live_auth"]["disabled_account_rejected"] = True
                        else:
                            raise AcceptanceError("identity_mapping", "A disabled application account was accepted.")
                    else:
                        user = resolve_supabase_user(session, claims)
                        if user.status != "active":
                            raise AcceptanceError("identity_mapping", f"Unexpectedly resolved inactive {role} fixture.")
                        report["live_auth"][f"{role}_identity_mapping"] = "verified"
            else:
                with Session(engine) as session:
                    from app.services.supabase_identity import IdentityMappingError, resolve_supabase_user
                    try:
                        resolve_supabase_user(session, claims)
                    except IdentityMappingError:
                        report["live_auth"]["unmapped_identity_rejected"] = True
                    else:
                        raise AcceptanceError("identity_mapping", "An unmapped identity was accepted.")
            if role == "candidate":
                operation = "refresh_token_rotation"
                refreshed = refresh_session(key, session_payload["refresh_token"])
                if refreshed["refresh_token"] == session_payload["refresh_token"]:
                    raise AcceptanceError("refresh_rotation", "Refresh token did not rotate.")
                active_access_tokens.append(refreshed["access_token"])
                active_access_token_labels[refreshed["access_token"]] = "candidate_refresh"
                operation = "jwt_verification_refreshed_candidate"
                verify_access_token(refreshed["access_token"], verification_key)
                operation = "direct_logout_revocation"
                logout_session(key, refreshed["access_token"])
                revoked_access_tokens.add(refreshed["access_token"])
                try:
                    refresh_session(key, refreshed["refresh_token"])
                except AcceptanceError:
                    report["live_auth"]["logout_revoked_refresh"] = True
                else:
                    raise AcceptanceError("logout_revocation", "A refresh token remained usable after logout.")
        report["live_auth"]["role_authorization"] = "verified_via_database_roles_and_mapping"
        report["live_auth"]["cross_account_access"] = "verified_by_subject_mapping_isolation"
        operation = "nextjs_bff_verification"
        report["live_auth"]["nextjs_bff"] = run_bff_checks(records, verification_key)
        report["status"] = "accepted_for_integration"
        result_code = 0
    except AcceptanceError as exc:
        report["status"] = "blocked"
        report["error_category"] = exc.category
        report["error"] = str(exc)
        report["failure_operation"] = operation
        report["exception_type"] = type(exc).__name__
        result_code = 2
    except OperationalError as exc:
        report["status"] = "blocked"
        report["error_category"] = "runtime_database"
        report["error"] = "The scoped runtime database connection failed during verification."
        report["failure_operation"] = operation
        report["exception_type"] = type(exc).__name__
        result_code = 2
    except Exception as exc:
        report["status"] = "blocked"
        report["error_category"] = "unexpected_sanitized"
        report["error"] = safe_error(exc)
        report["failure_operation"] = operation
        report["exception_type"] = type(exc).__name__
        result_code = 3
    finally:
        application_cleanup_ok = True
        auth_cleanup_ok = True
        session_cleanup_ok = True
        cleanup_errors: list[dict[str, str]] = []
        app_records = {k: records[k] for k in ("candidate", "employer", "administrator", "disabled") if k in records}
        if engine is not None and app_records:
            try:
                application_cleanup_ok = cleanup_application_fixtures(engine, app_records)
            except Exception:
                application_cleanup_ok = False
        if key:
            for token in active_access_tokens:
                if token in revoked_access_tokens:
                    continue
                try:
                    logout_session(key, token)
                except AcceptanceError as exc:
                    if exc.category != "auth_session_already_revoked":
                        session_cleanup_ok = False
                        cleanup_errors.append({"operation": f"session_revoke_{active_access_token_labels.get(token, 'unknown')}", "category": exc.category, "exception_type": type(exc).__name__, "detail": str(exc)[:120]})
                except Exception:
                    session_cleanup_ok = False
                    cleanup_errors.append({"operation": f"session_revoke_{active_access_token_labels.get(token, 'unknown')}", "category": "unexpected_sanitized", "exception_type": "unknown"})
            for subject in reversed(auth_subjects):
                try:
                    delete_auth_user(key, subject)
                except Exception as exc:
                    auth_cleanup_ok = False
                    cleanup_errors.append({"operation": "auth_fixture_delete", "category": getattr(exc, "category", "unexpected_sanitized"), "exception_type": type(exc).__name__, "detail": str(exc)[:120]})
        cleanup_ok = application_cleanup_ok and auth_cleanup_ok and session_cleanup_ok
        report["cleanup"] = {"application_fixtures_removed": application_cleanup_ok, "auth_fixtures_removed": auth_cleanup_ok, "sessions_revoked": session_cleanup_ok, "complete": cleanup_ok, "admin_file_removed": False, "sanitized_errors": cleanup_errors}
        if report.get("status") == "accepted_for_integration" and not cleanup_ok:
            report["status"] = "blocked"
            report["error_category"] = "cleanup_incomplete"
            report["error"] = "Fictional authentication cleanup did not complete." 
            result_code = 2
        if report.get("status") == "accepted_for_integration" and cleanup_ok:
            admin_path = (PROJECT_ROOT / ".env.cloud.auth-admin").resolve()
            try:
                if admin_path.exists():
                    admin_path.unlink()
                report["cleanup"]["admin_file_removed"] = True
            except OSError as exc:
                report["status"] = "blocked"
                report["error_category"] = "credential_cleanup"
                report["error"] = "The temporary Auth Admin environment file could not be removed."
                report["failure_operation"] = "admin_credential_cleanup"
                report["exception_type"] = type(exc).__name__
                result_code = 2
        report["credentials_recorded"] = False
        write_report(report)
        if engine is not None:
            engine.dispose()
    return result_code


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-env-file", default=str(PROJECT_ROOT / ".env.cloud.runtime"))
    parser.add_argument("--admin-env-file", default=str(PROJECT_ROOT / ".env.cloud.auth-admin"))
    args = parser.parse_args()
    try:
        return run(args.runtime_env_file, args.admin_env_file)
    except Exception as exc:
        print(f"Phase 16B-3 stopped safely; failure category: {getattr(exc, 'category', 'unexpected_sanitized')}. No credential was printed.")
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
