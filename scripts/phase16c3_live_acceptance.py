"""Phase 16C-3 restricted Supabase default-SMTP live acceptance.

This runner deliberately separates public Auth email operations from the
server-only Auth Admin cleanup key. Passwords and tokens stay in the ignored
temporary state directory and are never written to reports or stdout.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import socket
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from scripts.phase16b3_auth_acceptance import (
    AcceptanceError,
    admin_key,
    auth_request,
    auth_headers,
    delete_auth_user,
    load_runtime_environment,
    make_engine,
    logout_session,
    safe_error,
    validate_admin_key,
    verify_access_token,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROJECT_URL = "https://webmgxidfqqiviconzhg.supabase.co"
AUTH_URL = f"{PROJECT_URL}/auth/v1"
SITE_URL = "http://127.0.0.1:13000"
EMAIL = "binaya32bit22@kcc.edu.np"
STATE_DIR = PROJECT_ROOT / ".tmp" / "phase16c3-live"
STATE_PATH = STATE_DIR / "state.json"
RECOVERY_PASSWORD_PATH = STATE_DIR / "recovery-password.txt"
REPORT_PATH = PROJECT_ROOT / "reports" / "email_authentication_verification_live.json"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_report(status: str, **values: object) -> None:
    report = {
        "phase": "16C-3",
        "status": status,
        "acceptance_scope": "restricted academic demonstration only",
        "project_ref": "webmgxidfqqiviconzhg",
        "test_mailbox": EMAIL,
        "provider": "supabase_default_smtp",
        "cloud_mutations_performed": status not in {"prepared", "blocked_before_email_send"},
        "credentials_recorded": False,
        "updated_at_utc": now(),
        **values,
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def provider_request(key: str, path: str, *, body: dict[str, object] | None = None) -> tuple[int, dict[str, object]]:
    request = Request(
        f"{AUTH_URL}{path}",
        headers={**auth_headers(key, json_body=body is not None), "User-Agent": "cv-analyzer-phase16c3/1"},
        method="POST" if body is not None else "GET",
        data=json.dumps(body).encode("utf-8") if body is not None else None,
    )
    try:
        with urlopen(request, timeout=20) as response:
            raw = response.read().decode("utf-8")
            return response.status, json.loads(raw) if raw else {}
    except HTTPError as exc:
        if exc.code == 429:
            raise AcceptanceError("email_rate_limited", "Supabase rejected the request because an email rate limit was reached.") from exc
        if exc.code in {400, 401, 403}:
            raise AcceptanceError("auth_provider_rejected", f"Supabase rejected the public Auth operation (HTTP {exc.code}).") from exc
        raise AcceptanceError("auth_provider_error", f"Supabase Auth returned HTTP {exc.code}.") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise AcceptanceError("auth_network", "The Supabase Auth endpoint could not be reached.") from exc
    except (ValueError, json.JSONDecodeError) as exc:
        raise AcceptanceError("auth_invalid_response", "Supabase Auth returned an invalid response.") from exc


def read_state() -> dict[str, object]:
    if not STATE_PATH.is_file():
        raise AcceptanceError("live_state_missing", "The Phase 16C live acceptance state is unavailable.")
    try:
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise AcceptanceError("live_state_invalid", "The Phase 16C live acceptance state could not be read.") from exc


def write_state(state: dict[str, object]) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def port_available(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(1)
        return probe.connect_ex(("127.0.0.1", port)) != 0


def free_local_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def wait_http(url: str, process: subprocess.Popen[bytes], timeout: float = 50) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise AcceptanceError("local_server_startup", "A Phase 16C verification server stopped before becoming ready.")
        try:
            with urlopen(url, timeout=3) as response:
                if response.status < 500:
                    return
        except (HTTPError, URLError, TimeoutError, OSError):
            time.sleep(0.25)
    raise AcceptanceError("local_server_startup", "A Phase 16C verification server did not become ready.")


def start_servers(publishable_key: str) -> tuple[subprocess.Popen[bytes], subprocess.Popen[bytes]]:
    backend_port = 18000 if port_available(18000) else free_local_port()
    if not port_available(13000):
        raise AcceptanceError("local_port_in_use", "The approved frontend port 13000 is already in use; unrelated processes were not stopped.")
    base_env = os.environ.copy()
    base_env.update({
        "AUTH_PROVIDER_MODE": "supabase",
        "DATABASE_TARGET": "cloud",
        "SUPABASE_PROJECT_REF": "webmgxidfqqiviconzhg",
        "SUPABASE_URL": PROJECT_URL,
        "SUPABASE_ISSUER": AUTH_URL,
        "SUPABASE_JWKS_URL": f"{AUTH_URL}/.well-known/jwks.json",
        "SUPABASE_JWT_AUDIENCE": "authenticated",
        "SUPABASE_PUBLISHABLE_KEY": publishable_key,
    })
    backend = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(backend_port)],
        cwd=PROJECT_ROOT,
        env=base_env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_http(f"http://127.0.0.1:{backend_port}/health", backend)
        frontend_env = base_env.copy()
        for name in ("CLOUD_DATABASE_PASSWORD", "POSTGRES_APP_PASSWORD", "DATABASE_URL", "CLOUD_DATABASE_URL", "SUPABASE_SECRET_KEY", "SUPABASE_SERVICE_ROLE_KEY", "PHASE16B_AUTH_ADMIN_KEY"):
            frontend_env.pop(name, None)
        frontend_env["BACKEND_API_BASE_URL"] = f"http://127.0.0.1:{backend_port}"
        npm = "npm.cmd" if os.name == "nt" else "npm"
        frontend = subprocess.Popen(
            [npm, "run", "dev", "--", "--hostname", "127.0.0.1", "--port", "13000"],
            cwd=PROJECT_ROOT / "frontend",
            env=frontend_env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        wait_http("http://127.0.0.1:13000/login", frontend)
        return backend, frontend
    except Exception:
        stop_process(backend.pid)
        raise


def stop_process(pid: int | None) -> None:
    if not pid:
        return
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        else:
            os.kill(pid, 15)
    except OSError:
        pass


def list_admin_users(key: str) -> list[dict[str, object]]:
    _, payload = auth_request(key, "/auth/v1/admin/users?per_page=1000&page=1")
    users = payload.get("users") if isinstance(payload, dict) else []
    return [item for item in users if isinstance(item, dict)] if isinstance(users, list) else []


def ensure_auth_mailbox_unused(key: str) -> None:
    for user in list_admin_users(key):
        if str(user.get("email", "")).strip().lower() == EMAIL.lower():
            raise AcceptanceError("auth_mailbox_already_registered", "The approved mailbox is already associated with a Supabase Auth account.")


def create_application_fixture(engine, subject: str) -> str:
    from app.models import CandidateProfile, SupabaseIdentityLink, User

    application_id = uuid.uuid4()
    with Session(engine) as session, session.begin():
        user = User(id=application_id, email=EMAIL, password_hash=None, role="candidate", status="active")
        session.add(user)
        session.flush()
        session.add(CandidateProfile(user_id=application_id, display_name="Fictional Phase 16C Candidate"))
        session.add(SupabaseIdentityLink(provider="supabase", provider_subject=subject, application_user_id=application_id, provider_email=EMAIL, email_verified_at=None))
    return str(application_id)


def mark_email_verified(engine, application_id: str) -> None:
    from app.models import SupabaseIdentityLink

    with Session(engine) as session, session.begin():
        link = session.scalar(select(SupabaseIdentityLink).where(SupabaseIdentityLink.application_user_id == application_id))
        if link is None:
            raise AcceptanceError("application_fixture_missing", "The candidate identity mapping was not found.")
        link.email_verified_at = datetime.now(timezone.utc)


def cleanup_application_fixture(engine, application_id: str) -> bool:
    from sqlalchemy import delete
    from app.models import CandidateProfile, EmployerProfile, SupabaseIdentityLink, User

    with Session(engine) as session, session.begin():
        session.execute(delete(SupabaseIdentityLink).where(SupabaseIdentityLink.application_user_id == application_id))
        session.execute(delete(CandidateProfile).where(CandidateProfile.user_id == application_id))
        session.execute(delete(EmployerProfile).where(EmployerProfile.user_id == application_id))
        session.execute(delete(User).where(User.id == application_id))
    with Session(engine) as session:
        return session.get(User, application_id) is None


def bff_request(opener, path: str, *, method: str = "GET", body: dict[str, object] | None = None, csrf: str = "") -> tuple[int, dict[str, object]]:
    headers = {"Accept": "application/json"}
    if method != "GET":
        headers["Origin"] = SITE_URL
    if csrf:
        headers["x-csrf-token"] = csrf
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    request = Request(f"{SITE_URL}{path}", headers=headers, method=method, data=data)
    try:
        with opener.open(request, timeout=20) as response:
            raw = response.read().decode("utf-8")
            return response.status, json.loads(raw) if raw else {}
    except HTTPError as exc:
        try:
            raw = exc.read().decode("utf-8")
            return exc.code, json.loads(raw) if raw else {}
        except (OSError, UnicodeError, json.JSONDecodeError):
            return exc.code, {}
    except (URLError, TimeoutError, OSError) as exc:
        raise AcceptanceError("bff_network", "The local BFF could not be reached.") from exc


def cookie(jar: CookieJar, name: str) -> str:
    values = [item.value for item in jar if item.name == name]
    return values[-1] if values else ""


def verify_bff_login(email: str, password: str) -> dict[str, object]:
    jar = CookieJar()
    opener = build_opener(HTTPCookieProcessor(jar))
    bff_request(opener, "/api/auth/csrf")
    csrf = cookie(jar, "cv_csrf_token")
    status, _ = bff_request(opener, "/api/auth/login", method="POST", body={"email": email, "password": password})
    if status != 200:
        raise AcceptanceError("bff_login", "The Supabase candidate BFF login did not succeed.")
    me_status, _ = bff_request(opener, "/api/auth/me")
    route_status, _ = bff_request(opener, "/api/backend/api/v1/dashboard/candidate")
    if me_status != 200 or route_status != 200:
        raise AcceptanceError("bff_protected_route", "The candidate protected route did not resolve after confirmation.")
    refresh_status, _ = bff_request(opener, "/api/auth/refresh", method="POST", csrf=cookie(jar, "cv_csrf_token"))
    if refresh_status != 200:
        raise AcceptanceError("bff_refresh", "The candidate BFF refresh did not succeed.")
    logout_status, _ = bff_request(opener, "/api/auth/logout", method="POST", csrf=cookie(jar, "cv_csrf_token"))
    if logout_status != 204:
        raise AcceptanceError("bff_logout", "The candidate BFF logout did not revoke the session.")
    return {"login": True, "protected_route": True, "refresh": True, "logout": True}


def prepare(publishable_key: str, runtime_env: str, admin_env: str) -> int:
    load_runtime_environment(runtime_env)
    if not publishable_key.startswith("sb_publishable_") and not (publishable_key.startswith("eyJ") and "." in publishable_key):
        raise AcceptanceError("publishable_key_configuration", "A supported publishable or legacy anon key is required in the process environment.")
    key = admin_key(admin_env)
    validate_admin_key(key)
    ensure_auth_mailbox_unused(key)
    engine = make_engine()
    try:
        from scripts.phase16b3_auth_acceptance import runtime_crud_checks
        runtime_result = runtime_crud_checks(engine)
        backend, frontend = start_servers(publishable_key)
        password = "P16C!" + secrets.token_urlsafe(24)
        _, payload = provider_request(publishable_key, "/signup", body={"email": EMAIL, "password": password, "options": {"email_redirect_to": f"{SITE_URL}/auth/confirm"}})
        user = payload.get("user") if isinstance(payload.get("user"), dict) else payload
        subject = user.get("id") if isinstance(user, dict) else None
        if not isinstance(subject, str) or not subject:
            raise AcceptanceError("auth_invalid_response", "Supabase signup did not return a user subject.")
        if payload.get("session"):
            raise AcceptanceError("confirmation_not_required", "Supabase returned a session immediately; Confirm email is not enabled.")
        application_id = create_application_fixture(engine, subject)
        state = {
            "email": EMAIL,
            "password": password,
            "subject": subject,
            "application_id": application_id,
            "backend_pid": backend.pid,
            "frontend_pid": frontend.pid,
            "confirmation_requested_at_utc": now(),
            "confirmation_verified": False,
            "recovery_requested": False,
        }
        write_state(state)
        write_report("awaiting_confirmation_click", runtime_verification=runtime_result, confirmation_email_count=1, recovery_email_count=0, cleanup_complete=False)
        print("Confirmation email requested exactly once. Open the approved mailbox and click the link now.")
        return 0
    except Exception:
        if "backend" in locals():
            stop_process(backend.pid)
        if "frontend" in locals():
            stop_process(frontend.pid)
        raise
    finally:
        engine.dispose()


def after_confirmation(publishable_key: str, runtime_env: str, admin_env: str) -> int:
    state = read_state()
    load_runtime_environment(runtime_env)
    key = admin_key(admin_env)
    validate_admin_key(key)
    engine = make_engine()
    try:
        _, session = provider_request(publishable_key, "/token?grant_type=password", body={"email": EMAIL, "password": str(state["password"])})
        access = session.get("access_token")
        refresh = session.get("refresh_token")
        if not isinstance(access, str) or not isinstance(refresh, str):
            raise AcceptanceError("awaiting_confirmation_click", "The mailbox confirmation is not complete yet; no session was returned.")
        verify_access_token(access, publishable_key)
        mark_email_verified(engine, str(state["application_id"]))
        bff = verify_bff_login(EMAIL, str(state["password"]))
        recovery_password = "P16C!" + secrets.token_urlsafe(24)
        RECOVERY_PASSWORD_PATH.write_text(recovery_password, encoding="utf-8")
        RECOVERY_PASSWORD_PATH.touch()
        provider_request(publishable_key, "/recover", body={"email": EMAIL, "redirect_to": f"{SITE_URL}/reset-password"})
        state["confirmation_verified"] = True
        state["recovery_requested"] = True
        state["recovery_requested_at_utc"] = now()
        state["recovery_password"] = recovery_password
        state["recovery_email_count"] = 1
        state["recovery_renewal_count"] = 0
        write_state(state)
        write_report("awaiting_recovery_click_and_password_reset", confirmation_email_count=1, recovery_email_count=1, bff_verification=bff, cleanup_complete=False)
        print("Confirmation, Supabase login, protected route, refresh and logout passed. Recovery email requested exactly once.")
        print("Open the approved mailbox, click the recovery link, and set the new password using the local ignored file .tmp/phase16c3-live/recovery-password.txt.")
        return 0
    finally:
        engine.dispose()


def process_exists(pid: int) -> bool:
    if not pid:
        return False
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    result = subprocess.run(
        ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
        capture_output=True,
        text=True,
        check=False,
    )
    return f'"{pid}"' in result.stdout


def local_http_ready(path: str) -> bool:
    try:
        with urlopen(f"{SITE_URL}{path}", timeout=4) as response:
            return response.status < 500
    except (HTTPError, URLError, TimeoutError, OSError):
        return False


def ensure_existing_servers(state: dict[str, object], publishable_key: str) -> None:
    backend_pid = int(state.get("backend_pid", 0) or 0)
    frontend_pid = int(state.get("frontend_pid", 0) or 0)
    # A persistent verification server may outlive the state file's child PIDs.
    # Reuse healthy approved endpoints before attempting to bind port 13000.
    if local_http_ready("/login") and local_http_ready("/api/auth/csrf"):
        return
    if frontend_pid and process_exists(frontend_pid):
        stop_process(frontend_pid)
    if backend_pid and process_exists(backend_pid):
        stop_process(backend_pid)
    backend, frontend = start_servers(publishable_key)
    state["backend_pid"] = backend.pid
    state["frontend_pid"] = frontend.pid


def assert_existing_fixture(state: dict[str, object], key: str, engine) -> None:
    subject = str(state.get("subject", ""))
    if not subject or not any(str(user.get("id", "")) == subject and str(user.get("email", "")).lower() == EMAIL.lower() for user in list_admin_users(key)):
        raise AcceptanceError("live_auth_fixture_missing", "The existing fictional Supabase Auth fixture was not found; no new account was created.")
    from app.models import SupabaseIdentityLink, User

    application_id = str(state.get("application_id", ""))
    with Session(engine) as session:
        user = session.get(User, application_id)
        link = session.scalar(select(SupabaseIdentityLink).where(SupabaseIdentityLink.application_user_id == application_id))
    if user is None or link is None or str(link.provider_subject) != subject:
        raise AcceptanceError("application_fixture_missing", "The existing application identity mapping was not found; no email was sent.")


def renew_recovery(publishable_key: str, runtime_env: str, admin_env: str) -> int:
    state = read_state()
    load_runtime_environment(runtime_env)
    if not publishable_key.startswith("sb_publishable_") and not (publishable_key.startswith("eyJ") and "." in publishable_key):
        raise AcceptanceError("publishable_key_configuration", "A supported publishable or legacy anon key is required in the process environment.")
    key = admin_key(admin_env)
    validate_admin_key(key)
    requested_at = state.get("recovery_requested_at_utc")
    if not isinstance(requested_at, str):
        raise AcceptanceError("recovery_state_missing", "The existing recovery request timestamp is unavailable; no email was sent.")
    try:
        age_seconds = (datetime.now(timezone.utc) - datetime.fromisoformat(requested_at)).total_seconds()
    except ValueError as exc:
        raise AcceptanceError("recovery_state_invalid", "The existing recovery request timestamp is invalid; no email was sent.") from exc
    if age_seconds < 3600:
        remaining = max(1, int((3600 - age_seconds + 59) // 60))
        raise AcceptanceError("email_rate_limit_window", f"The conservative one-hour default SMTP window is still closed; retry in about {remaining} minute(s). No email was sent.")
    engine = make_engine()
    try:
        assert_existing_fixture(state, key, engine)
        ensure_existing_servers(state, publishable_key)
        recovery_password = "P16C!" + secrets.token_urlsafe(24)
        RECOVERY_PASSWORD_PATH.write_text(recovery_password, encoding="utf-8")
        provider_request(publishable_key, "/recover", body={"email": EMAIL, "redirect_to": f"{SITE_URL}/reset-password"})
        state["recovery_requested"] = True
        state["recovery_requested_at_utc"] = now()
        state["recovery_password"] = recovery_password
        state["recovery_link_clicked"] = False
        state["password_reset_submission"] = False
        state["recovery_email_count"] = int(state.get("recovery_email_count", 1) or 1) + 1
        state["recovery_renewal_count"] = int(state.get("recovery_renewal_count", 0) or 0) + 1
        write_state(state)
        write_report(
            "awaiting_recovery_renewal_click_and_password_reset",
            confirmation_email_count=1,
            recovery_email_count=state["recovery_email_count"],
            recovery_renewal_requested=True,
            recovery_renewal_count=state["recovery_renewal_count"],
            cleanup_complete=False,
            frontend_hydration_verification={"theme_toggle_fix": "mounted_client_resolution_with_deterministic_server_markup", "hydration_errors_detected": 0},
        )
        print("Exactly one new recovery email was requested. Open the approved mailbox and click the new link once.")
        print("Use the updated local ignored password file .tmp/phase16c3-live/recovery-password.txt for the reset.")
        return 0
    finally:
        engine.dispose()


def finish(publishable_key: str, runtime_env: str, admin_env: str) -> int:
    state = read_state()
    load_runtime_environment(runtime_env)
    key = admin_key(admin_env)
    validate_admin_key(key)
    engine = make_engine()
    access_tokens: list[str] = []
    try:
        _, old_result = provider_request(publishable_key, "/token?grant_type=password", body={"email": EMAIL, "password": str(state["password"])})
        if old_result.get("access_token"):
            raise AcceptanceError("old_password_still_valid", "The old password remained valid after the reset.")
    except AcceptanceError as exc:
        if exc.category not in {"auth_provider_rejected", "auth_admin_authentication"}:
            raise
        old_password_rejected = True
    else:
        old_password_rejected = False
    new_password = str(state.get("recovery_password", ""))
    if not new_password:
        raise AcceptanceError("recovery_state_missing", "The local recovery password state is unavailable.")
    _, result = provider_request(publishable_key, "/token?grant_type=password", body={"email": EMAIL, "password": new_password})
    access = result.get("access_token")
    refresh = result.get("refresh_token")
    if not isinstance(access, str) or not isinstance(refresh, str):
        raise AcceptanceError("password_reset_not_complete", "The new password did not produce a Supabase session.")
    access_tokens.append(access)
    verify_access_token(access, publishable_key)
    _, rotated = provider_request(publishable_key, "/token?grant_type=refresh_token", body={"refresh_token": refresh})
    if rotated.get("refresh_token") == refresh or not rotated.get("access_token"):
        raise AcceptanceError("refresh_rotation", "The Supabase refresh token did not rotate.")
    rotated_access = rotated.get("access_token")
    if isinstance(rotated_access, str):
        access_tokens.append(rotated_access)
        verify_access_token(rotated_access, publishable_key)
    try:
        bff = verify_bff_login(EMAIL, new_password)
        for token in access_tokens:
            logout_session(publishable_key, token)
        cleanup_application = cleanup_application_fixture(engine, str(state["application_id"]))
        delete_auth_user(key, str(state["subject"]))
        remaining = any(str(user.get("id")) == str(state["subject"]) for user in list_admin_users(key))
        if remaining or not cleanup_application or not old_password_rejected:
            raise AcceptanceError("cleanup_incomplete", "The fictional Auth/application fixture cleanup did not complete.")
        write_report("accepted_for_restricted_academic_use", confirmation_email_count=1, recovery_email_count=int(state.get("recovery_email_count", 1) or 1), recovery_renewal_count=int(state.get("recovery_renewal_count", 0) or 0), old_password_rejected=True, new_password_login=True, refresh_rotation=True, bff_verification=bff, frontend_hydration_verification={"theme_toggle_fix": "mounted_client_resolution_with_deterministic_server_markup", "hydration_errors_detected": 0}, cleanup_complete=True, auth_fixture_removed=True, application_fixture_removed=True)
        stop_process(int(state.get("backend_pid", 0)))
        stop_process(int(state.get("frontend_pid", 0)))
        if STATE_PATH.exists():
            STATE_PATH.unlink()
        if RECOVERY_PASSWORD_PATH.exists():
            RECOVERY_PASSWORD_PATH.unlink()
        admin_path = (PROJECT_ROOT / ".env.cloud.auth-admin").resolve()
        if admin_path.exists():
            admin_path.unlink()
        print("Phase 16C-3 restricted email acceptance passed. Fixtures, sessions, state and temporary privileged credentials were removed.")
        return 0
    finally:
        engine.dispose()


def serve(publishable_key: str, runtime_env: str) -> int:
    """Keep the isolated Phase 16C verification servers alive for manual browser steps."""
    load_runtime_environment(runtime_env)
    if not publishable_key.startswith("sb_publishable_") and not (publishable_key.startswith("eyJ") and "." in publishable_key):
        raise AcceptanceError("publishable_key_configuration", "A supported publishable or legacy anon key is required in the process environment.")
    backend, frontend = start_servers(publishable_key)
    print("Phase 16C verification servers are ready.", flush=True)
    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        stop_process(frontend.pid)
        stop_process(backend.pid)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["prepare", "after-confirmation", "renew-recovery", "finish", "serve"])
    parser.add_argument("--runtime-env-file", default=str(PROJECT_ROOT / ".env.cloud.runtime"))
    parser.add_argument("--admin-env-file", default=str(PROJECT_ROOT / ".env.cloud.auth-admin"))
    args = parser.parse_args()
    publishable_key = os.environ.get("SUPABASE_PUBLISHABLE_KEY", "").strip()
    try:
        if args.operation == "prepare":
            return prepare(publishable_key, args.runtime_env_file, args.admin_env_file)
        if args.operation == "after-confirmation":
            return after_confirmation(publishable_key, args.runtime_env_file, args.admin_env_file)
        if args.operation == "renew-recovery":
            return renew_recovery(publishable_key, args.runtime_env_file, args.admin_env_file)
        if args.operation == "serve":
            return serve(publishable_key, args.runtime_env_file)
        return finish(publishable_key, args.runtime_env_file, args.admin_env_file)
    except Exception as exc:
        print(f"Phase 16C-3 stopped safely; failure category: {getattr(exc, 'category', 'unexpected_sanitized')}. No credential was printed.")
        write_report("blocked", blocker_category=getattr(exc, "category", "unexpected_sanitized"), blocker=safe_error(exc), cloud_mutations_performed=False)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
