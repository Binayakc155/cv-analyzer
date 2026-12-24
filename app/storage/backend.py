from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from app.config import get_settings


class StorageBackendError(RuntimeError):
    """A storage operation failed without exposing provider credentials."""


def normalize_signed_url(project_url: str, storage_base: str, value: str) -> str:
    """Normalize SDK/REST signed URL variants without duplicating /storage/v1."""
    if not value or "\n" in value or "\r" in value:
        raise StorageBackendError("Supabase Storage returned an invalid signed URL")
    if value.startswith("https://") or value.startswith("http://"):
        return value
    root = project_url.rstrip("/")
    if value.startswith("/storage/v1/"):
        return root + value
    if value.startswith("/"):
        return storage_base.rstrip("/") + value
    return storage_base.rstrip("/") + "/" + value


@dataclass(frozen=True)
class RemoteObject:
    bucket: str
    path: str
    size_bytes: int
    sha256: str
    content_type: str


class SupabaseStorageBackend:
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.supabase_url or not settings.supabase_storage_server_key:
            raise StorageBackendError("Supabase Storage server configuration is incomplete")
        self.base_url = settings.supabase_url.rstrip("/") + "/storage/v1"
        self.key = settings.supabase_storage_server_key
        self.timeout = settings.supabase_storage_timeout_seconds

    def _request(self, method: str, endpoint: str, body: bytes | None = None, content_type: str | None = None) -> bytes:
        headers = {
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
        }
        if content_type:
            headers["Content-Type"] = content_type
        request = Request(self.base_url + endpoint, data=body, headers=headers, method=method)
        try:
            with urlopen(request, timeout=self.timeout) as response:
                return response.read()
        except (HTTPError, URLError, TimeoutError) as exc:
            raise StorageBackendError(f"Supabase Storage {method} request failed") from exc

    def put(self, bucket: str, path: str, content: bytes, content_type: str) -> None:
        self._request(
            "POST",
            f"/object/{quote(bucket, safe='')}/{quote(path, safe='/')}",
            content,
            content_type,
        )

    def get(self, bucket: str, path: str) -> bytes:
        return self._request("GET", f"/object/{quote(bucket, safe='')}/{quote(path, safe='/')}")

    def delete(self, bucket: str, path: str) -> None:
        self._request("DELETE", f"/object/{quote(bucket, safe='')}", json.dumps({"prefixes": [path]}).encode(), "application/json")

    def signed_url(self, bucket: str, path: str, expires_in: int) -> str:
        body = json.dumps({"expiresIn": expires_in}).encode()
        raw = self._request("POST", f"/object/sign/{quote(bucket, safe='')}/{quote(path, safe='/')}", body, "application/json")
        try:
            value = json.loads(raw.decode())
            signed = value.get("signedURL") or value.get("signedUrl")
            if not signed:
                raise ValueError
            return normalize_signed_url(get_settings().supabase_url, self.base_url, signed)
        except (ValueError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise StorageBackendError("Supabase Storage returned an invalid signed URL") from exc


def using_supabase_storage() -> bool:
    return get_settings().storage_backend.strip().lower() == "supabase"


def get_supabase_storage() -> SupabaseStorageBackend:
    return SupabaseStorageBackend()


def cache_bytes(prefix: str, content: bytes, suffix: str) -> Path:
    root = Path(tempfile.gettempdir()) / "cv-analyzer-storage-cache"
    root.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(prefix=prefix, suffix=suffix, dir=root, delete=False)
    try:
        handle.write(content)
        return Path(handle.name)
    finally:
        handle.close()
