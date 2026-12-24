"""Non-mutating preflight for the exposed Supabase server-only key.

The preflight verifies only the replacement key through a read-only Auth Admin
request. It never probes the revoked key, prints credentials, or records Auth
user rows. Revocation remains operator-confirmed unless independent dashboard
audit evidence is supplied.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORT = PROJECT_ROOT / "reports" / "phase17d_key_rotation_preflight_v1.json"
PROJECT_REF = "webmgxidfqqiviconzhg"


def auth_admin_probe(values: dict[str, str]) -> dict[str, Any]:
    """Verify replacement-key authentication without retaining response rows."""
    # .env.cloud.admin intentionally stores the database URI and server key;
    # it may omit SUPABASE_URL. Use only the fixed, reviewed production ref as
    # the project-scoped fallback—never infer a URL from a secret or database
    # password-bearing value.
    supabase_url = values.get("SUPABASE_URL", "").strip().rstrip("/") or f"https://{PROJECT_REF}.supabase.co"
    key = values.get("SUPABASE_AUTH_ADMIN_KEY", "").strip() or values.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not supabase_url or not key:
        return {"status": "not_run", "http_status": None, "safe_code": "configuration_missing"}
    request = urllib.request.Request(
        f"{supabase_url}/auth/v1/admin/users?page=1&per_page=1",
        headers={
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
            "User-Agent": "cv-analyzer-auth-admin-preflight/1.0",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            status = int(response.status)
            response.read()
    except urllib.error.HTTPError as exc:
        status = int(exc.code)
        try:
            exc.read()
        except Exception:
            pass
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {"status": "failed", "http_status": None, "safe_code": type(exc).__name__}
    if status == 200:
        return {"status": "passed", "http_status": status, "safe_code": "ok"}
    if status in (401, 403):
        return {"status": "failed", "http_status": status, "safe_code": "admin_key_rejected"}
    return {"status": "failed", "http_status": status, "safe_code": "auth_admin_http_error"}


def load_names(path: Path) -> tuple[dict[str, str], str | None]:
    values: dict[str, str] = {}
    try:
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith(("#", ";")) or "=" not in line:
                continue
            name, value = line.split("=", 1)
            name = name.strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            values[name] = value
    except (OSError, UnicodeError) as exc:
        return {}, type(exc).__name__
    return values, None


def git_state(relative_path: str) -> dict[str, bool]:
    def succeeds(args: list[str]) -> bool:
        return subprocess.run(args, cwd=PROJECT_ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False).returncode == 0

    return {
        "ignored": succeeds(["git", "check-ignore", "--quiet", "--", relative_path]),
        "tracked": succeeds(["git", "ls-files", "--error-unmatch", "--", relative_path]),
    }


def describe_file(path: Path) -> dict[str, Any]:
    relative = path.relative_to(PROJECT_ROOT).as_posix()
    result: dict[str, Any] = {
        "file": relative,
        "exists": path.is_file(),
        "readable": False,
        "admin_key_variable_present": False,
        "admin_key_format": "not_checked",
        "git": git_state(relative),
        "error": None,
    }
    values, error = load_names(path) if path.is_file() else ({}, None)
    if error:
        result["error"] = error
        return result
    result["readable"] = path.is_file()
    key = values.get("SUPABASE_AUTH_ADMIN_KEY", "").strip() or values.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    result["admin_key_variable_present"] = bool(key)
    if not key:
        result["admin_key_format"] = "missing"
    elif key.startswith("<") or key.lower().startswith("paste-"):
        result["admin_key_format"] = "placeholder"
    elif key.startswith("sb_secret_"):
        result["admin_key_format"] = "modern_secret_key"
    elif key.count(".") == 2:
        result["admin_key_format"] = "legacy_jwt_key"
    else:
        result["admin_key_format"] = "unrecognized_server_key_format"
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Check local server-only Supabase key rotation readiness")
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument(
        "--operator-confirmed-revocation",
        action="store_true",
        help="record the operator's dashboard revocation attestation; does not independently verify it",
    )
    args = parser.parse_args()
    files = [PROJECT_ROOT / ".env.cloud.admin", PROJECT_ROOT / ".env.cloud.auth-admin", PROJECT_ROOT / ".env.cloud.admin.replacement.local"]
    primary_values, primary_error = load_names(files[0])
    probe = auth_admin_probe(primary_values) if primary_error is None else {
        "status": "not_run", "http_status": None, "safe_code": primary_error
    }
    replacement_passed = probe["status"] == "passed"
    report: dict[str, Any] = {
        "phase": "17D-key-rotation-preflight",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "manual_rotation_required",
        "production_mutations_performed": False,
        "credentials_or_key_values_recorded": False,
        "revocation_verified": False,
        "operator_confirmed_revocation": bool(args.operator_confirmed_revocation),
        "independently_verified_revocation": False,
        "replacement_key_required": not replacement_passed,
        "replacement_key_probe": probe,
        "files": [describe_file(path) for path in files],
        "manual_action": "Retain dashboard/audit evidence for revocation; the old key is never probed by this tool.",
    }
    if replacement_passed:
        report["status"] = "replacement_probe_passed_operator_revocation_unverified"
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"phase17d_key_rotation_status={report['status']}")
    print(f"report={args.report}")
    print("credentials_and_key_values_printed=false")
    return 0 if replacement_passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
