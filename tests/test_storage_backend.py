from pathlib import Path
from uuid import uuid4

import pytest

from app.config import get_settings
from app.storage import report_storage, resume_storage
from app.storage.backend import StorageBackendError, SupabaseStorageBackend


def test_supabase_storage_requires_server_only_key(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "storage_backend", "supabase")
    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_storage_server_key", "")
    with pytest.raises(RuntimeError, match="SERVER_KEY"):
        settings.validate_storage_configuration()


def test_local_backend_remains_default_and_report_round_trip(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "storage_backend", "local")
    monkeypatch.setattr(settings, "report_storage_root", str(tmp_path))
    uri, checksum, size = report_storage.store_report(uuid4(), b"{}", "json")
    assert report_storage.resolve_report(uri).read_bytes() == b"{}"
    assert checksum and size == 2


def test_remote_resume_failure_does_not_leave_local_file(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "storage_backend", "supabase")
    monkeypatch.setattr(settings, "resume_storage_root", str(tmp_path))
    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_storage_server_key", "server-only-test-key")

    def fail(*_args, **_kwargs):
        raise StorageBackendError("failure")

    monkeypatch.setattr(SupabaseStorageBackend, "put", fail)
    with pytest.raises(resume_storage.StorageValidationError):
        resume_storage.store_stream(__import__("io").BytesIO(b"%PDF-1.7\n"), owner_id=uuid4(), filename="x.pdf", content_type="application/pdf")
    assert not [item for item in Path(tmp_path).rglob("*") if item.is_file()]
