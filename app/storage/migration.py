from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Protocol

from app.storage.backend import StorageBackendError


class MigrationObjectStore(Protocol):
    def put(self, bucket: str, path: str, content: bytes, content_type: str) -> None: ...

    def get(self, bucket: str, path: str) -> bytes: ...


@dataclass(frozen=True)
class MigrationResult:
    status: str
    bucket: str
    path: str
    size_bytes: int
    sha256: str


def migrate_object(
    store: MigrationObjectStore,
    *,
    bucket: str,
    path: str,
    content: bytes,
    content_type: str,
    expected_sha256: str,
    expected_size: int,
    max_bytes: int,
    already_uploaded: bool = False,
) -> MigrationResult:
    """Upload one object only after local integrity and capacity checks.

    The caller must perform database ownership authorization before invoking this
    primitive. It never deletes a source object and is safe to retry.
    """
    if not bucket or not path or path.startswith("/") or ".." in path.split("/"):
        raise ValueError("Invalid storage destination")
    if len(content) != expected_size:
        raise ValueError("Storage source size does not match the database manifest")
    if len(content) > max_bytes:
        raise ValueError("Storage object exceeds the configured capacity")
    digest = hashlib.sha256(content).hexdigest()
    if digest != expected_sha256:
        raise ValueError("Storage source checksum does not match the database manifest")
    if already_uploaded:
        existing = store.get(bucket, path)
        if len(existing) != expected_size or hashlib.sha256(existing).hexdigest() != digest:
            raise StorageBackendError("Existing storage object failed idempotency verification")
        return MigrationResult("already_verified", bucket, path, len(existing), digest)
    store.put(bucket, path, content, content_type)
    uploaded = store.get(bucket, path)
    if len(uploaded) != expected_size or hashlib.sha256(uploaded).hexdigest() != digest:
        raise StorageBackendError("Uploaded storage object failed checksum verification")
    return MigrationResult("uploaded_verified", bucket, path, len(uploaded), digest)
