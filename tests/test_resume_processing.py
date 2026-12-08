import asyncio
import io
import uuid
from pathlib import Path

import httpx
import pytest
from docx import Document
from pypdf import PdfWriter

from app.config import get_settings
from app.main import app
from app.services.document_parser import parse_document
from app.storage.resume_storage import StorageValidationError, store_stream


def request(method: str, path: str, **kwargs) -> httpx.Response:
    async def run() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.request(method, path, **kwargs)
    return asyncio.run(run())


def test_document_parsers_support_txt_docx_and_scanned_pdf(tmp_path: Path) -> None:
    txt = tmp_path / "resume.txt"
    txt.write_text("Fictional Candidate\nPython and PostgreSQL", encoding="utf-8")
    assert parse_document(txt).text.startswith("Fictional Candidate")

    docx = tmp_path / "resume.docx"
    document = Document()
    document.add_paragraph("Fictional Candidate")
    table = document.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "Python"
    document.save(docx)
    parsed_docx = parse_document(docx)
    assert parsed_docx.table_count == 1 and "Python" in parsed_docx.text

    pdf = tmp_path / "scanned.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    with pdf.open("wb") as stream:
        writer.write(stream)
    assert parse_document(pdf).status == "ocr_required"


def test_storage_rejects_invalid_and_oversized_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "resume_storage_root", str(tmp_path))
    owner = uuid.uuid4()
    with pytest.raises(StorageValidationError):
        store_stream(io.BytesIO(b"not a pdf"), owner_id=owner, filename="resume.pdf", content_type="application/pdf")
    monkeypatch.setattr(settings, "max_resume_bytes", 3)
    with pytest.raises(StorageValidationError):
        store_stream(io.BytesIO(b"four"), owner_id=owner, filename="resume.txt", content_type="text/plain")


@pytest.mark.integration
def test_authenticated_upload_duplicate_extraction_and_delete(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if not __import__("os").getenv("DATABASE_URL"):
        pytest.skip("DATABASE_URL is not configured")
    settings = get_settings()
    monkeypatch.setattr(settings, "resume_storage_root", str(tmp_path))
    suffix = uuid.uuid4().hex
    email = f"resume-{suffix}@example.com"
    password = "ResumePassword123"
    registered = request("POST", "/api/v1/auth/register", json={"email": email, "password": password, "role": "candidate", "display_name": "Fictional Candidate"})
    assert registered.status_code == 201
    token = request("POST", "/api/v1/auth/login", json={"email": email, "password": password}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    content = b"Fictional Candidate\nEmail: candidate@example.com\nPhone: +1 555 010 1234\nPython developer with PostgreSQL experience."
    uploaded = request("POST", "/api/v1/resumes/upload", headers=headers, files={"file": ("resume.txt", content, "text/plain")})
    assert uploaded.status_code == 201
    resume_id = uploaded.json()["id"]
    duplicate = request("POST", "/api/v1/resumes/upload", headers=headers, files={"file": ("copy.txt", content, "text/plain")})
    assert duplicate.status_code == 409
    extraction = request("POST", f"/api/v1/resumes/{resume_id}/extract", headers=headers)
    assert extraction.status_code == 200, extraction.text
    body = extraction.json()
    assert body["status"] == "completed" and body["review_required"] is True
    assert "model_provenance" in body and body["extracted_text"]
    assert request("GET", "/api/v1/resumes", headers=headers, params={"limit": 1}).json()["total"] >= 1
    downloaded = request("GET", f"/api/v1/resumes/{resume_id}/download", headers=headers)
    assert downloaded.status_code == 200 and downloaded.content == content
    deleted = request("DELETE", f"/api/v1/resumes/{resume_id}", headers=headers)
    assert deleted.status_code == 204
    assert request("GET", f"/api/v1/resumes/{resume_id}", headers=headers).status_code == 404
