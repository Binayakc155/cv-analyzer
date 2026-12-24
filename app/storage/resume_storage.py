from __future__ import annotations

import hashlib
import io
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID, uuid4

from app.config import get_settings
from app.storage.backend import StorageBackendError, cache_bytes, get_supabase_storage, using_supabase_storage

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
ALLOWED_MIME_TYPES = {"application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "text/plain", "application/octet-stream"}


class StorageValidationError(ValueError):
    pass


@dataclass(frozen=True)
class StoredResume:
    relative_path: str
    absolute_path: Path
    size_bytes: int
    sha256: str
    extension: str
    mime_type: str


def storage_root() -> Path:
    root = Path(get_settings().resume_storage_root)
    if not root.is_absolute():
        root = Path(__file__).resolve().parents[2] / root
    root.mkdir(parents=True, exist_ok=True)
    return root.resolve()


def _validate_docx_archive(path: Path) -> None:
    try:
        with zipfile.ZipFile(path) as archive:
            total = 0
            for info in archive.infolist():
                name = Path(info.filename)
                if name.is_absolute() or ".." in name.parts:
                    raise StorageValidationError("Unsafe DOCX archive path")
                total += info.file_size
                if total > get_settings().max_docx_uncompressed_bytes:
                    raise StorageValidationError("DOCX archive exceeds decompression limit")
            if "[Content_Types].xml" not in archive.namelist() or "word/document.xml" not in archive.namelist():
                raise StorageValidationError("Malformed DOCX file")
            if archive.testzip() is not None:
                raise StorageValidationError("Corrupt DOCX archive")
    except zipfile.BadZipFile as exc:
        raise StorageValidationError("Malformed DOCX file") from exc


def validate_signature(path: Path, extension: str) -> None:
    with path.open("rb") as stream:
        header = stream.read(8)
    if extension == ".pdf" and not header.startswith(b"%PDF-"):
        raise StorageValidationError("File is not a valid PDF signature")
    if extension == ".docx" and not header.startswith(b"PK"):
        raise StorageValidationError("File is not a valid DOCX signature")
    if extension == ".docx":
        _validate_docx_archive(path)


def store_stream(stream, *, owner_id: UUID, filename: str, content_type: str | None) -> StoredResume:
    settings = get_settings()
    extension = Path(filename or "").suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise StorageValidationError("Only PDF, DOCX, and TXT files are supported")
    if content_type and content_type not in ALLOWED_MIME_TYPES:
        raise StorageValidationError("Unsupported content type")
    owner_dir = storage_root() / str(owner_id)
    owner_dir.mkdir(parents=True, exist_ok=True)
    target = owner_dir / f"{uuid4().hex}{extension}"
    hasher = hashlib.sha256()
    size = 0
    try:
        with target.open("xb") as destination:
            while True:
                chunk = stream.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > settings.max_resume_bytes:
                    raise StorageValidationError("Resume exceeds the 10 MB size limit")
                hasher.update(chunk)
                destination.write(chunk)
        if size == 0:
            raise StorageValidationError("Resume file is empty")
        validate_signature(target, extension)
        mime = content_type or {".pdf": "application/pdf", ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", ".txt": "text/plain"}[extension]
        relative = str(target.relative_to(storage_root()))
        if using_supabase_storage():
            remote_path = f"candidate/{owner_id}/{target.name}"
            try:
                get_supabase_storage().put(settings.supabase_storage_resumes_bucket, remote_path, target.read_bytes(), mime)
            except StorageBackendError:
                raise StorageValidationError("Resume could not be stored")
            target.unlink(missing_ok=True)
            relative = remote_path
        return StoredResume(relative, target, size, hasher.hexdigest(), extension, mime)
    except Exception:
        target.unlink(missing_ok=True)
        raise


def resolve_storage_path(relative_path: str) -> Path:
    if using_supabase_storage():
        if not relative_path.startswith("candidate/") or ".." in Path(relative_path).parts:
            raise FileNotFoundError("Stored resume is unavailable")
        try:
            content = get_supabase_storage().get(get_settings().supabase_storage_resumes_bucket, relative_path)
            return cache_bytes("resume-", content, Path(relative_path).suffix)
        except StorageBackendError as exc:
            raise FileNotFoundError("Stored resume is unavailable") from exc
    root = storage_root()
    candidate = (root / relative_path).resolve()
    if root not in candidate.parents or not candidate.is_file():
        raise FileNotFoundError("Stored resume is unavailable")
    return candidate


def delete_stored_file(relative_path: str) -> None:
    if using_supabase_storage():
        if not relative_path.startswith("candidate/") or ".." in Path(relative_path).parts:
            return
        try:
            get_supabase_storage().delete(get_settings().supabase_storage_resumes_bucket, relative_path)
        except StorageBackendError:
            return
        return
    try:
        resolve_storage_path(relative_path).unlink(missing_ok=True)
    except FileNotFoundError:
        return
