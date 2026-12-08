import json
from uuid import uuid4

from app.services.report_service import serialize_payload
from app.storage import report_storage


def test_report_serializers_produce_expected_formats():
    payload = {"scope": "candidate", "value": "=formula", "items": ["fictional"]}
    content, media_type, extension = serialize_payload(payload, "json", "Test")
    assert media_type == "application/json" and extension == "json"
    assert json.loads(content)["scope"] == "candidate"
    csv_content, csv_type, csv_ext = serialize_payload(payload, "csv", "Test")
    assert csv_type == "text/csv" and csv_ext == "csv" and b"'=formula" in csv_content
    pdf_content, pdf_type, pdf_ext = serialize_payload(payload, "pdf", "Test")
    assert pdf_type == "application/pdf" and pdf_ext == "pdf" and pdf_content.startswith(b"%PDF")


def test_report_storage_rejects_path_escape(tmp_path, monkeypatch):
    settings = report_storage.settings
    monkeypatch.setattr(settings, "report_storage_root", str(tmp_path))
    uri, checksum, size = report_storage.store_report(uuid4(), b"{}", "json")
    assert size == 2 and len(checksum) == 64
    assert report_storage.resolve_report(uri).read_bytes() == b"{}"
    try:
        report_storage.resolve_report("../secrets.json")
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("path escape was accepted")
