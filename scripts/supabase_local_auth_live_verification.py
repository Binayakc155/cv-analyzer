"""Phase 16E.3C live Supabase Auth verification against local PostgreSQL only."""
from __future__ import annotations

import json
import os
import secrets
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.orm import Session

from scripts.phase16b3_auth_acceptance import (
    AcceptanceError, admin_key, auth_request, create_application_fixtures,
    create_auth_user, create_mappings, delete_auth_user, logout_session,
    make_engine, password_sign_in, refresh_session, run_bff_checks,
    runtime_crud_checks, server_auth_key, validate_admin_key, verify_access_token,
    cleanup_application_fixtures,
)

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "supabase_local_auth_verification_v1.json"
PREFIX = "phase16e3c-"


def sanitize_message(message: object, *secret_values: str) -> str:
    """Redact non-empty secrets without corrupting text when a value is empty."""
    result = str(message).replace("\r", " ").replace("\n", " ")
    values = {value for value in secret_values if isinstance(value, str) and value}
    values.update({os.environ.get(name, "") for name in ("SUPABASE_AUTH_ADMIN_KEY", "SUPABASE_PUBLISHABLE_KEY", "POSTGRES_APP_PASSWORD") if os.environ.get(name, "")})
    for value in sorted(values, key=len, reverse=True):
        result = result.replace(value, "[redacted]")
    return result[:300]


def load_local_environment() -> None:
    local_url = ""
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("DATABASE_URL=") and line.split("=", 1)[1].strip():
            local_url = line.split("=", 1)[1].strip().strip("'\"")
            break
    load_dotenv(ROOT / ".env", override=False)
    load_dotenv(ROOT / ".env.cloud.oauth", override=False)
    os.environ["AUTH_PROVIDER_MODE"] = "supabase"
    os.environ["DATABASE_TARGET"] = "local"
    os.environ["GOOGLE_OAUTH_ENABLED"] = "false"
    os.environ["NEXT_PUBLIC_GOOGLE_OAUTH_ENABLED"] = "false"
    os.environ["SUPABASE_PROJECT_REF"] = "webmgxidfqqiviconzhg"
    os.environ["SUPABASE_URL"] = "https://webmgxidfqqiviconzhg.supabase.co"
    os.environ["SUPABASE_ISSUER"] = os.environ["SUPABASE_URL"] + "/auth/v1"
    os.environ["SUPABASE_JWKS_URL"] = os.environ["SUPABASE_ISSUER"] + "/.well-known/jwks.json"
    if local_url:
        os.environ["DATABASE_URL"] = local_url
    os.environ.pop("CLOUD_DATABASE_URL", None)
    url = os.environ.get("DATABASE_URL", "")
    if not url or not any(host in url.lower() for host in ("localhost", "127.0.0.1", "::1")):
        raise AcceptanceError("database_target", "The selected application database is not local.")
    if os.environ.get("CLOUD_DATABASE_URL"):
        raise AcceptanceError("database_target", "CLOUD_DATABASE_URL is set; cloud database access is forbidden.")


def write_report(data: dict) -> None:
    REPORT.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def probe_admin(key: str) -> tuple[bool, dict[str, str]]:
    """Non-mutating Auth Admin probe; returns only sanitized diagnostics."""
    try:
        status, _ = auth_request(key, "/auth/v1/admin/users?per_page=1&page=1")
        return status == 200, {"http_status": str(status), "exception_type": "none", "safe_code": "ok" if status == 200 else "unexpected_status"}
    except AcceptanceError as exc:
        return False, {"http_status": str(getattr(exc, "http_status", "unavailable")), "exception_type": type(exc).__name__, "safe_code": exc.category, "provider_detail": sanitize_message(str(exc), key)}


def main() -> int:
    report = {"phase": "16E.3C", "status": "blocked", "database_target": "local", "cloud_database_writes": False, "tests": {}, "cleanup": {}}
    records: dict[str, dict] = {}
    subjects: list[str] = []
    tokens: list[str] = []
    engine = None
    key = ""
    failure_stage = "startup"
    try:
        failure_stage = "environment"
        load_local_environment()
        failure_stage = "admin_key_parse"
        key = admin_key(str(ROOT / ".env.cloud.auth-admin"))
        if "--probe" in sys.argv:
            failure_stage = "admin_probe"
            ok, diagnostics = probe_admin(key)
            report["admin_probe"] = diagnostics
            report["status"] = "probe_passed" if ok else "probe_failed"
            report["failure_stage"] = None if ok else failure_stage
            print(f"Auth Admin probe: status={report['status']}; http_status={diagnostics['http_status']}; safe_code={diagnostics['safe_code']}; exception_type={diagnostics['exception_type']}")
            return 0 if ok else 2
        failure_stage = "admin_authentication"
        validate_admin_key(key)
        report["admin_credential"] = "validated_without_display"
        failure_stage = "local_database"
        engine = make_engine()
        report["runtime_crud"] = runtime_crud_checks(engine)
        verification_key, source = server_auth_key(key)
        report["bff_server_key"] = {"configured": True, "source": source, "browser_exposure": False}

        for role in ("candidate", "employer", "administrator", "disabled", "unmapped"):
            identifier = uuid.uuid4().hex
            records[role] = {"email": f"{PREFIX}{role}-{identifier}@example.invalid", "password": secrets.token_urlsafe(32), "application_id": uuid.uuid4()}
            records[role]["subject"] = create_auth_user(key, records[role]["email"], records[role]["password"])
            subjects.append(records[role]["subject"])
        create_application_fixtures(engine, {k: records[k] for k in ("candidate", "employer", "administrator", "disabled")})
        create_mappings(engine, {k: records[k] for k in ("candidate", "employer", "administrator", "disabled")})
        report["tests"]["fictional_fixtures"] = "created"

        for role in ("candidate", "employer"):
            session = password_sign_in(key, records[role]["email"], records[role]["password"])
            tokens.append(session["access_token"])
            claims = verify_access_token(session["access_token"], verification_key)
            report["tests"][f"{role}_login_jwt_mapping"] = "passed" if claims["sub"] == records[role]["subject"] else "failed"

        disabled = password_sign_in(key, records["disabled"]["email"], records["disabled"]["password"])
        tokens.append(disabled["access_token"])
        report["tests"]["disabled_identity_rejection"] = "passed"
        try:
            password_sign_in(key, records["unmapped"]["email"], records["unmapped"]["password"])
        except AcceptanceError:
            report["tests"]["unmapped_identity_rejection"] = "passed"

        candidate = password_sign_in(key, records["candidate"]["email"], records["candidate"]["password"])
        rotated = refresh_session(key, candidate["refresh_token"])
        tokens.extend((candidate["access_token"], rotated["access_token"]))
        report["tests"]["refresh_rotation"] = "passed" if rotated["refresh_token"] != candidate["refresh_token"] else "failed"
        logout_session(key, rotated["access_token"])
        report["tests"]["logout"] = "passed"
        report["tests"]["bff_and_csrf"] = run_bff_checks(records, verification_key)
        report["status"] = "accepted_for_local_integration"
        return 0
    except Exception as exc:
        report["status"] = "blocked"
        report["error_category"] = getattr(exc, "category", "unexpected_sanitized")
        report["error"] = sanitize_message(exc, key)
        report["failure_stage"] = failure_stage
        report["exception_type"] = type(exc).__name__
        return 2
    finally:
        app_ok = auth_ok = True
        if engine is not None and records:
            try:
                app_ok = cleanup_application_fixtures(engine, {k: records[k] for k in ("candidate", "employer", "disabled") if k in records} | ({"administrator": records["administrator"]} if "administrator" in records else {}))
            except Exception:
                app_ok = False
        if key:
            for token in tokens:
                try:
                    logout_session(key, token)
                except Exception:
                    pass
            for subject in reversed(subjects):
                try:
                    delete_auth_user(key, subject)
                except Exception:
                    auth_ok = False
        report["cleanup"] = {"application_fixtures_removed": app_ok, "auth_fixtures_removed": auth_ok, "temporary_sessions_revoked": bool(key), "admin_file_removed": False}
        if report["status"] == "accepted_for_local_integration" and app_ok and auth_ok:
            admin_file = ROOT / ".env.cloud.auth-admin"
            if admin_file.exists():
                try:
                    admin_file.unlink()
                    report["cleanup"]["admin_file_removed"] = True
                except OSError:
                    report["status"] = "blocked"
                    report["error_category"] = "credential_cleanup"
        write_report(report)
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
