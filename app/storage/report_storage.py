from __future__ import annotations

import hashlib
import re
from pathlib import Path
from uuid import UUID

from app.config import settings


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
    filename = f"{report_id}.{extension}"
    path = (_root() / filename).resolve()
    if path.parent != _root():
        raise ReportStorageError("Invalid report path")
    path.write_bytes(content)
    return str(Path(settings.report_storage_root) / filename), hashlib.sha256(content).hexdigest(), len(content)


def resolve_report(storage_uri: str) -> Path:
    if not storage_uri or re.search(r"[<>:\"|?*]", Path(storage_uri).name):
        raise FileNotFoundError("Report is unavailable")
    root = _root()
    path = (root / Path(storage_uri).name).resolve()
    if path.parent != root or not path.is_file():
        raise FileNotFoundError("Report is unavailable")
    return path


def delete_report(storage_uri: str | None) -> None:
    if not storage_uri:
        return
    try:
        resolve_report(storage_uri).unlink(missing_ok=True)
    except FileNotFoundError:
        return
