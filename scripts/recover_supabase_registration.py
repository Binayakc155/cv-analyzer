"""Complete one confirmed Supabase registration without repeating signup.

This is an interactive recovery helper for an account whose email is already
confirmed but whose signed registration intent was lost before local
provisioning. The password is read without echo, and tokens are kept in memory
only. The backend still performs the normal provider-subject and uniqueness
checks; no email-only linking is attempted.
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

from app.config import Settings
from app.core.supabase_auth import SupabaseTokenVerifier


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _request_json(url: str, *, method: str, body: dict | None = None, headers: dict[str, str] | None = None) -> tuple[int, dict]:
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8") if body is not None else None,
        headers={"Accept": "application/json", "Content-Type": "application/json", **(headers or {})},
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            raw = response.read().decode("utf-8")
            return response.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        # Read only a bounded, sanitized response body for actionable status.
        raw = exc.read(4096).decode("utf-8", errors="replace")
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            body = {}
        return exc.code, body if isinstance(body, dict) else {}


def main() -> int:
    parser = argparse.ArgumentParser(description="Recover one confirmed Supabase registration")
    parser.add_argument("--email", required=True)
    parser.add_argument("--role", choices=("candidate", "employer"), required=True)
    parser.add_argument("--display-name")
    parser.add_argument("--organization-name")
    parser.add_argument("--backend-url", default=os.environ.get("BACKEND_API_BASE_URL", "http://127.0.0.1:8002"))
    args = parser.parse_args()

    load_dotenv(PROJECT_ROOT / ".env.cloud.oauth", override=False)
    project_ref = os.environ.get("SUPABASE_PROJECT_REF", "").strip()
    supabase_url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    publishable_key = os.environ.get("SUPABASE_PUBLISHABLE_KEY", "").strip()
    issuer = os.environ.get("SUPABASE_ISSUER", "").strip()
    jwks_url = os.environ.get("SUPABASE_JWKS_URL", "").strip()
    audience = os.environ.get("SUPABASE_JWT_AUDIENCE", "authenticated").strip()
    if not project_ref or not supabase_url.startswith("https://") or not publishable_key or not issuer or not jwks_url:
        print("registration_recovery_status=blocked:configuration")
        return 2

    password = getpass.getpass("Supabase password (input hidden): ")
    access_token = ""
    try:
        auth_status, auth_body = _request_json(
            f"{supabase_url}/auth/v1/token?grant_type=password",
            method="POST",
            body={"email": args.email, "password": password},
            headers={"apikey": publishable_key, "User-Agent": "cv-analyzer-registration-recovery/1"},
        )
        access_token = str(auth_body.get("access_token", ""))
        if auth_status != 200 or not access_token:
            print(f"registration_recovery_status=failed:supabase_auth_http_{auth_status}")
            return 2

        settings = Settings(
            auth_provider_mode="supabase",
            supabase_project_ref=project_ref,
            supabase_url=supabase_url,
            supabase_issuer=issuer,
            supabase_jwks_url=jwks_url,
            supabase_jwt_audience=audience,
            supabase_publishable_key=publishable_key,
        )
        verifier = SupabaseTokenVerifier(settings)
        claims = verifier.verify(access_token)
        trusted_user = verifier.fetch_user(access_token)
        expected_email = args.email.strip().lower()
        if (
            str(trusted_user.get("id", "")) != str(claims.get("sub", ""))
            or str(trusted_user.get("email", "")).strip().lower() != expected_email
            or str(claims.get("email", "")).strip().lower() != expected_email
            or not trusted_user.get("email_confirmed_at")
        ):
            print("registration_recovery_status=failed:trusted_confirmed_identity_mismatch")
            return 2

        backend = args.backend_url.rstrip("/")
        intent_status, intent_body = _request_json(
            f"{backend}/api/v1/auth/registration-intent",
            method="POST",
            body={
                "email": args.email,
                "role": args.role,
                "display_name": args.display_name,
                "organization_name": args.organization_name,
            },
        )
        proof = str(intent_body.get("registration_proof", ""))
        if intent_status != 200 or not proof:
            print(f"registration_recovery_status=failed:registration_intent_http_{intent_status}")
            return 2

        provision_status, provision_body = _request_json(
            f"{backend}/api/v1/auth/oauth/email",
            method="POST",
            body={"registration_proof": proof},
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if provision_status != 200:
            detail = str(provision_body.get("detail", "")).split("\n", 1)[0]
            safe_code = detail.split(":", 1)[0] if detail else f"http_{provision_status}"
            print(f"registration_recovery_status=blocked:{safe_code}")
            print("identity_or_application_conflict_preserved=true")
            return 2
        print("registration_recovery_status=passed")
        print(f"provisioned_role={provision_body.get('role', 'unknown')}")
        print("trusted_subject_and_credentials_printed=false")
        return 0
    except Exception as exc:
        print(f"registration_recovery_status=failed:{type(exc).__name__}")
        print("trusted_subject_and_credentials_printed=false")
        return 2
    finally:
        password = ""
        access_token = ""


if __name__ == "__main__":
    raise SystemExit(main())
