from __future__ import annotations

import hashlib
import re
from pathlib import Path
from uuid import UUID

from app.config import settings
from app.storage.backend import StorageBackendError, cache_bytes, get_supabase_storage, using_supabase_storage


class ReportStorageError(ValueError):
    pass


def _root() -> Path:
    root = Path(settings.report_storage_root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def store_report(report_id: UUID, content: bytes, extension: str) -> tuple[str, str, int]:
    if len(content) > settings.max_report_bytes:
        raise ReportStorageError("Report exceeds the configured size limit")
    if extension not in {"json", "pdf", "csv"}:
        raise ReportStorageError("Unsupported report format")
    checksum = hashlib.sha256(content).hexdigest()
    if using_supabase_storage():
        path = f"reports/{report_id}.{extension}"
        try:
            get_supabase_storage().put(settings.supabase_storage_reports_bucket, path, content, {"json": "application/json", "pdf": "application/pdf", "csv": "text/csv"}[extension])
        except StorageBackendError as exc:
            raise ReportStorageError("Report could not be stored") from exc
        return path, checksum, len(content)
    filename = f"{report_id}.{extension}"
    path = (_root() / filename).resolve()
    if path.parent != _root():
        raise ReportStorageError("Invalid report path")
    path.write_bytes(content)
    return str(Path(settings.report_storage_root) / filename), checksum, len(content)


def resolve_report(storage_uri: str) -> Path:
    if not storage_uri or re.search(r"[<>:\"|?*]", Path(storage_uri).name):
        raise FileNotFoundError("Report is unavailable")
    if using_supabase_storage():
        if not storage_uri.startswith("reports/") or ".." in Path(storage_uri).parts:
            raise FileNotFoundError("Report is unavailable")
        try:
            content = get_supabase_storage().get(settings.supabase_storage_reports_bucket, storage_uri)
            return cache_bytes("report-", content, Path(storage_uri).suffix)
        except StorageBackendError as exc:
            raise FileNotFoundError("Report is unavailable") from exc
    root = _root()
    path = (root / Path(storage_uri).name).resolve()
    if path.parent != root or not path.is_file():
        raise FileNotFoundError("Report is unavailable")
    return path


def delete_report(storage_uri: str | None) -> None:
    if not storage_uri:
        return
    if using_supabase_storage():
        if not storage_uri.startswith("reports/") or ".." in Path(storage_uri).parts:
            return
        try:
            get_supabase_storage().delete(settings.supabase_storage_reports_bucket, storage_uri)
        except StorageBackendError:
            pass
        return
    try:
        resolve_report(storage_uri).unlink(missing_ok=True)
    except FileNotFoundError:
        return
