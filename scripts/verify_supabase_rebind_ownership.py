"""Interactive, non-persistent proof for one Supabase identity rebind.

The password is read with echo disabled and is never written to disk, logs, or
the process environment. Access and refresh tokens remain in memory only.
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

from app.config import Settings
from app.core.supabase_auth import SupabaseTokenVerifier


PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXPECTED_PROJECT = "webmgxidfqqiviconzhg"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    parser.add_argument("--subject", required=True)
    args = parser.parse_args()

    load_dotenv(PROJECT_ROOT / ".env.cloud.oauth", override=False)
    project_ref = os.environ.get("SUPABASE_PROJECT_REF", "").strip()
    supabase_url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    publishable_key = os.environ.get("SUPABASE_PUBLISHABLE_KEY", "").strip()
    issuer = os.environ.get("SUPABASE_ISSUER", "").strip()
    jwks_url = os.environ.get("SUPABASE_JWKS_URL", "").strip()
    audience = os.environ.get("SUPABASE_JWT_AUDIENCE", "authenticated").strip()
    if project_ref != EXPECTED_PROJECT or not supabase_url.startswith("https://") or not publishable_key or not issuer or not jwks_url:
        print("ownership_status=blocked:configuration")
        return 2

    password = getpass.getpass("Supabase password (input hidden): ")
    try:
        body = json.dumps({"email": args.email, "password": password}).encode("utf-8")
        request = urllib.request.Request(
            f"{supabase_url}/auth/v1/token?grant_type=password",
            data=body,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "apikey": publishable_key,
                "User-Agent": "cv-analyzer-rebind-ownership/1",
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
        access_token = payload.get("access_token")
        if not isinstance(access_token, str) or not access_token:
            print("ownership_status=failed:missing_access_token")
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
        claims = SupabaseTokenVerifier(settings).verify(access_token)
        user_request = urllib.request.Request(
            f"{supabase_url}/auth/v1/user",
            headers={
                "Accept": "application/json",
                "apikey": publishable_key,
                "Authorization": f"Bearer {access_token}",
                "User-Agent": "cv-analyzer-rebind-ownership/1",
            },
            method="GET",
        )
        with urllib.request.urlopen(user_request, timeout=20) as user_response:
            trusted_user = json.loads(user_response.read().decode("utf-8"))
        subject_ok = str(claims.get("sub", "")) == args.subject
        email_ok = str(trusted_user.get("email", "")).strip().lower() == args.email.strip().lower() and str(claims.get("email", "")).strip().lower() == args.email.strip().lower()
        subject_record_ok = str(trusted_user.get("id", "")) == str(claims.get("sub", "")) == args.subject
        verified = bool(trusted_user.get("email_confirmed_at"))
        print(f"ownership_status={'passed' if subject_ok and email_ok and verified else 'failed:claim_mismatch'}")
        print("jwt_signature_issuer_audience_expiry=validated")
        print(f"expected_subject_match={subject_ok}")
        print(f"trusted_user_subject_match={subject_record_ok}")
        print(f"email_match={email_ok}")
        print(f"email_verified={verified}")
        print("password_and_tokens_printed=false")
        return 0 if subject_ok and email_ok and verified else 2
    except Exception as exc:
        print(f"ownership_status=failed:{type(exc).__name__}")
        print("password_and_tokens_printed=false")
        return 2
    finally:
        password = ""


if __name__ == "__main__":
    raise SystemExit(main())
