"""Read-only production Storage reconciliation for the Phase 17D gate.

It compares local report references with private production Storage objects.
The Storage list endpoint is used only for enumeration; this script never
uploads, deletes, or overwrites objects. No paths, rows, credentials, or file
contents are printed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

from scripts.phase17c_final_readiness import connect_read_only, load_env, parse_pg_uri, required
from scripts.phase17d_production_migration import (
    PRODUCTION_REF,
    StorageTransfer,
    canonical_storage_key,
    merge_missing_env_values,
    storage_object_endpoint,
    validate_storage_path,
)

ROOT = Path(__file__).resolve().parents[1]


def source_database_config(path: Path) -> tuple[dict, str]:
    """Use the same root .env/password fallback as the full-dataset runner."""
    values = load_env(path.resolve())
    uri = required(values, "DATABASE_URL")
    target = parse_pg_uri(uri, values.get("POSTGRES_APP_PASSWORD", ""))
    ca_path = values.get("DATABASE_CA_PATH", "")
    return target, ca_path


def _request(base: str, key: str, method: str, endpoint: str, body: bytes | None = None):
    headers = {"apikey": key, "Authorization": f"Bearer {key}"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    request = Request(base + endpoint, data=body, headers=headers, method=method)
    try:
        with urlopen(request, timeout=30) as response:
            return response.status, response.read()
    except Exception as exc:
        status = getattr(exc, "code", None)
        if status is not None:
            return int(status), getattr(exc, "read", lambda: b"")()
        raise RuntimeError(f"storage_read_only_request_failed:{type(exc).__name__}") from exc


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _remote_path(uri: str) -> str:
    key = canonical_storage_key("reports", uri)
    return key if key.startswith("reports/") else "reports/" + key


def _storage_key(remote_path: str) -> str:
    prefix = "reports/"
    if not remote_path.startswith(prefix):
        raise RuntimeError("storage_remote_path_bucket_mismatch")
    return remote_path[len(prefix) :]


def _response_details(status: int, body: bytes) -> dict[str, object]:
    details: dict[str, object] = {"http_status": status, "supabase_error_code": None, "supabase_error_message": None}
    try:
        payload = json.loads(body.decode("utf-8"))
        if isinstance(payload, dict):
            details["supabase_error_code"] = payload.get("code") or payload.get("error") or payload.get("statusCode")
            details["supabase_error_message"] = payload.get("message") or payload.get("error_description")
    except (UnicodeDecodeError, json.JSONDecodeError):
        pass
    if isinstance(details["supabase_error_message"], str):
        details["supabase_error_message"] = re.sub(r"https?://[^\s]+", "[redacted-url]", details["supabase_error_message"][:240])
    return details


def _list_objects(base: str, key: str, bucket: str = "reports") -> set[str]:
    """Recursively enumerate files; folder rows are not objects."""
    names: set[str] = set()
    visited: set[str] = set()

    def visit(prefix: str) -> None:
        if prefix in visited:
            return
        visited.add(prefix)
        offset = 0
        while True:
            payload = json.dumps(
                {"prefix": prefix, "limit": 1000, "offset": offset, "sortBy": {"column": "name", "order": "asc"}}
            ).encode()
            status, body = _request(base, key, "POST", f"/object/list/{bucket}", payload)
            if status != 200:
                raise RuntimeError(f"storage_list_failed:http_{status}")
            entries = json.loads(body.decode("utf-8"))
            if not isinstance(entries, list):
                raise RuntimeError("storage_list_invalid_response")
            for entry in entries:
                if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
                    continue
                name = entry["name"]
                # Storage folder rows have no object id/metadata. Object rows
                # retain their complete nested name.
                is_folder = entry.get("id") in (None, "") and entry.get("metadata") in (None, {})
                if is_folder:
                    visit(prefix + name.rstrip("/") + "/")
                else:
                    names.add(bucket + "/" + prefix + name)
            if len(entries) < 1000:
                break
            offset += len(entries)

    visit("")
    return names


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-env", type=Path, default=ROOT / ".env")
    parser.add_argument("--target-env", type=Path, default=ROOT / ".env.cloud.admin")
    parser.add_argument("--supplemental-target-env", type=Path, default=ROOT / ".env.cloud.runtime")
    parser.add_argument("--source-root", type=Path, default=ROOT)
    parser.add_argument("--single-object", action="store_true")
    parser.add_argument("--max-seconds", type=int, default=300)
    parser.add_argument("--progress-every", type=int, default=50)
    args = parser.parse_args()

    source_values = load_env(args.source_env.resolve())
    target_values = load_env(args.target_env.resolve())
    if args.supplemental_target_env.is_file():
        target_values = merge_missing_env_values(target_values, load_env(args.supplemental_target_env.resolve()))
    if target_values.get("SUPABASE_PROJECT_REF") not in (None, "", PRODUCTION_REF):
        raise RuntimeError("production_project_reference_mismatch")

    base = target_values["SUPABASE_URL"].rstrip("/") + "/storage/v1"
    key = target_values["SUPABASE_STORAGE_SERVER_KEY"]
    report: dict[str, object] = {
        "status": "blocked",
        "production_mutations_performed": False,
        "credentials_or_paths_printed": False,
        "bucket_privacy": {},
        "reports": {},
    }
    for bucket in ("resumes", "reports"):
        status, body = _request(base, key, "GET", f"/bucket/{bucket}")
        if status != 200:
            raise RuntimeError(f"bucket_read_failed:{bucket}:http_{status}")
        details = json.loads(body.decode("utf-8"))
        report["bucket_privacy"][bucket] = details.get("public") is False

    source_target, ca_path = source_database_config(args.source_env)
    connection = connect_read_only(source_target, ca_path)
    try:
        rows = connection.execute(
            "SELECT storage_uri, content_sha256, file_size_bytes FROM public.reports WHERE storage_uri IS NOT NULL"
        ).fetchall()
    finally:
        connection.rollback()
        connection.close()

    transfer = StorageTransfer(target_values, args.source_root.resolve())
    remote_names = _list_objects(base, key)
    expected_names: set[str] = set()
    expected_by_remote: dict[str, tuple[str, object, object]] = {}
    for uri, expected_hash, expected_size in rows:
        expected_by_remote[_remote_path(str(uri))] = (str(uri), expected_hash, expected_size)

    if args.single_object:
        if not remote_names:
            print(json.dumps({"status": "blocked", "reason": "no_remote_report_objects", "production_mutations_performed": False}))
            return 2
        matching_names = sorted(remote_names & set(expected_by_remote))
        if not matching_names:
            print(json.dumps({"status": "blocked", "reason": "no_matching_local_remote_key", "production_mutations_performed": False}))
            return 2
        remote_path = matching_names[0]
        status, body = _request(base, key, "GET", storage_object_endpoint("reports", _storage_key(remote_path)))
        expected = expected_by_remote.get(remote_path)
        checksum_match = None
        if expected and status == 200:
            local_path = transfer.source_file("reports", expected[0])
            if local_path.is_file():
                checksum_match = len(body) == local_path.stat().st_size and hashlib.sha256(body).hexdigest() == _sha256(local_path)
        result = {
            "status": "passed" if status == 200 and checksum_match is True else "blocked",
            "production_mutations_performed": False,
            "download_status": "passed" if status == 200 else "failed",
            "remote_object_key_available": True,
            "remote_key_matches_local_reference": expected is not None,
            "checksum_match": checksum_match,
            **_response_details(status, body),
        }
        print(json.dumps(result, separators=(",", ":"), sort_keys=True))
        return 0 if result["status"] == "passed" else 2

    identical = missing_remote = missing_local = conflicts = api_errors = 0
    started = time.monotonic()
    matching_names = remote_names & set(expected_by_remote)
    if not matching_names:
        raise RuntimeError("storage_key_set_has_no_overlap")
    for uri, expected_hash, expected_size in rows:
        if time.monotonic() - started > args.max_seconds:
            raise RuntimeError("storage_reconciliation_timeout")
        remote_path = _remote_path(str(uri))
        validate_storage_path(remote_path)
        expected_names.add(remote_path)
        local_path = transfer.source_file("reports", str(uri))
        if not local_path.is_file():
            missing_local += 1
            continue
        content_hash = _sha256(local_path)
        if expected_size is not None and local_path.stat().st_size != int(expected_size):
            conflicts += 1
            continue
        if expected_hash and content_hash != str(expected_hash).lower():
            conflicts += 1
            continue
        if remote_path not in matching_names:
            missing_remote += 1
            continue
        status, body = _request(base, key, "GET", storage_object_endpoint("reports", _storage_key(remote_path)))
        if status == 404:
            missing_remote += 1
        elif status == 200 and len(body) == local_path.stat().st_size and hashlib.sha256(body).hexdigest() == content_hash:
            identical += 1
        elif status == 200:
            conflicts += 1
        else:
            api_errors += 1
        processed = identical + missing_remote + conflicts + api_errors
        if args.progress_every > 0 and processed % args.progress_every == 0:
            print(f"storage_reconciliation_progress={processed}", file=sys.stderr)

    report["reports"] = {
        "local_references": len(rows),
        "remote_objects": len(remote_names),
        "identical_objects": identical,
        "missing_remote_objects": missing_remote,
        "missing_local_sources": missing_local,
        "conflicting_objects": conflicts,
        "api_errors": api_errors,
        "additional_remote_objects": len(remote_names - expected_names),
    }
    report["status"] = "passed" if all(report["bucket_privacy"].values()) and conflicts == 0 and api_errors == 0 and missing_remote == 0 else "blocked"
    print(json.dumps(report, separators=(",", ":"), sort_keys=True))
    return 0 if report["status"] == "passed" else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        message = str(exc)
        for secret_name in ("password", "passwd", "pwd", "token", "apikey", "authorization"):
            message = message.replace(secret_name, "secret")
        print(f"phase17d_storage_reconciliation_status=blocked:{type(exc).__name__}:{message[:240]}")
        raise SystemExit(2)
