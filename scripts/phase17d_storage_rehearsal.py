"""Synthetic, rehearsal-only Supabase Storage integration test.

This runner reads only the ignored rehearsal environment file, refuses the
production project, never prints credentials, and cleans up its own object.
It does not create buckets or change policies.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from uuid import uuid4

from app.storage.backend import normalize_signed_url

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".env.cloud.rehearsal.local"
REHEARSAL_REF = "klwxduuedqjeuiilorgm"
PRODUCTION_REF = "webmgxidfqqiviconzhg"


def is_private_access_denial(status: int) -> bool:
    return status in {400, 401, 403, 404}


def read_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        values[name.strip()] = value.strip().strip('"').strip("'")
    values.update({name: value for name, value in os.environ.items() if name.startswith("SUPABASE_") or name in {"STORAGE_BACKEND"}})
    return values


class StorageClient:
    def __init__(self, base_url: str, key: str):
        self.base = base_url.rstrip("/") + "/storage/v1"
        self.key = key

    def request(self, method: str, path: str, body: bytes | None = None, *, auth: bool = True, content_type: str | None = None):
        headers = {}
        if auth:
            headers.update({"apikey": self.key, "Authorization": f"Bearer {self.key}"})
        if content_type:
            headers["Content-Type"] = content_type
        request = urllib.request.Request(self.base + path, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read()


def main() -> int:
    values = read_env(ENV_FILE)
    ref = values.get("SUPABASE_PROJECT_REF", "")
    if ref != REHEARSAL_REF or ref == PRODUCTION_REF:
        raise RuntimeError("storage_rehearsal_requires_rehearsal_project")
    base_url = values.get("SUPABASE_URL", "")
    key = values.get("SUPABASE_STORAGE_SERVER_KEY", "")
    if not base_url.startswith("https://") or not key or key.startswith("<"):
        raise RuntimeError("missing_rehearsal_storage_configuration")
    if values.get("SUPABASE_AUTH_ADMIN_KEY") == key:
        raise RuntimeError("storage_key_must_be_separate_from_auth_admin_key")

    client = StorageClient(base_url, key)
    buckets = {}
    for bucket in ("resumes", "reports"):
        status, _ = client.request("GET", f"/bucket/{urllib.parse.quote(bucket, safe='')}")
        if status != 200:
            raise RuntimeError(f"rehearsal_bucket_missing:{bucket}:http_{status}")
        buckets[bucket] = True

    content = b"synthetic phase17d storage object\n"
    digest = hashlib.sha256(content).hexdigest()
    bucket = "resumes"
    path = f"rehearsal/phase17d/{uuid4().hex}.txt"
    uploaded = False
    results = {"project_ref": ref, "production_mutations_performed": False, "bucket_checks": buckets}
    try:
        status, _ = client.request("POST", f"/object/{bucket}/{path}", content, content_type="text/plain")
        if status not in {200, 201}:
            raise RuntimeError(f"upload_failed:http_{status}")
        uploaded = True
        status, downloaded = client.request("GET", f"/object/{bucket}/{path}")
        if status != 200 or downloaded != content or hashlib.sha256(downloaded).hexdigest() != digest:
            raise RuntimeError("download_checksum_failed")
        signed_body = json.dumps({"expiresIn": 60}).encode()
        status, raw = client.request("POST", f"/object/sign/{bucket}/{path}", signed_body, content_type="application/json")
        if status != 200:
            raise RuntimeError(f"signed_url_failed:http_{status}")
        signed_value = json.loads(raw.decode())
        signed = signed_value.get("signedURL") or signed_value.get("signedUrl")
        if not signed:
            raise RuntimeError("signed_url_response_invalid")
        signed = normalize_signed_url(base_url, client.base, signed)
        try:
            with urllib.request.urlopen(signed, timeout=10) as response:
                signed_status, signed_content = response.status, response.read()
        except urllib.error.HTTPError as exc:
            signed_status, signed_content = exc.code, b""
        if signed_status != 200 or signed_content != content:
            raise RuntimeError(f"signed_url_content_failed:http_{signed_status}")
        unauth_request = urllib.request.Request(f"{base_url.rstrip('/')}/storage/v1/object/{bucket}/{path}")
        try:
            with urllib.request.urlopen(unauth_request, timeout=10) as response:
                unauth_status = response.status
        except urllib.error.HTTPError as exc:
            unauth_status = exc.code
        # Storage may answer a private object request with 400, 401, 403, or
        # 404 depending on gateway/API version; all are access-denied outcomes.
        if not is_private_access_denial(unauth_status):
            raise RuntimeError(f"unauthorized_access_not_rejected:http_{unauth_status}")
        results.update({"upload": "passed", "download_checksum": "passed", "signed_url": "passed", "unauthorized_access": "passed"})
    finally:
        if uploaded:
            status, _ = client.request("DELETE", f"/object/{bucket}", json.dumps({"prefixes": [path]}).encode(), content_type="application/json")
            results["cleanup"] = "passed" if status in {200, 204} else f"failed_http_{status}"
            deleted_status, _ = client.request("GET", f"/object/{bucket}/{path}")
            results["deleted_object_rejected"] = "passed" if deleted_status in {400, 404} else f"failed_http_{deleted_status}"
    print(json.dumps(results, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"phase17d_storage_rehearsal_status=blocked:{type(exc).__name__}:{exc}")
        raise SystemExit(2)
