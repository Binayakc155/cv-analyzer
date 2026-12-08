from __future__ import annotations

import json

from pypdf import PdfReader

from app.services.report_service import serialize_payload


def test_professional_report_serializers_preserve_metadata_unicode_and_formula_safety():
    payload = {
        "scope": "candidate",
        "summary": "München – fictional résumé review",
        "value": "=not_a_formula",
        "evidence": ["Long text that remains structured and review-required."],
    }
    metadata = {
        "brand": "CV Analyzer",
        "report_type": "candidate_dashboard",
        "generated_at": "2026-12-09T00:00:00+00:00",
        "authorized_subject": "candidate account",
        "human_review_required": True,
        "source_ids": {"fictional": True},
        "limitations": ["Synthetic fictional report only."],
    }

    json_content, json_type, json_ext = serialize_payload(payload, "json", "Candidate Dashboard", metadata)
    assert json_type == "application/json" and json_ext == "json"
    assert json.loads(json_content)["_report_metadata"]["brand"] == "CV Analyzer"
    assert "München" in json_content.decode("utf-8")

    csv_content, csv_type, csv_ext = serialize_payload(payload, "csv", "Candidate Dashboard", metadata)
    assert csv_type == "text/csv" and csv_ext == "csv"
    assert b"'=not_a_formula" in csv_content

    pdf_content, pdf_type, pdf_ext = serialize_payload(payload, "pdf", "Candidate Dashboard", metadata)
    assert pdf_type == "application/pdf" and pdf_ext == "pdf" and pdf_content.startswith(b"%PDF")
    reader = PdfReader(__import__("io").BytesIO(pdf_content))
    assert len(reader.pages) >= 1
    extracted = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert "CV Analyzer" in extracted
    assert "Candidate Dashboard" in extracted


def test_report_serializer_keeps_null_values_unavailable():
    content, _, _ = serialize_payload({"score": None, "items": []}, "json", "Unavailable values")
    body = json.loads(content)
    assert body["score"] is None
    assert body["items"] == []
