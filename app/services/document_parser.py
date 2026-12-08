from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from app.config import get_settings


@dataclass(frozen=True)
class ParsedDocument:
    text: str
    page_count: int | None
    paragraph_count: int | None
    table_count: int | None
    status: str
    warnings: list[str]


def normalize_text(value: str) -> str:
    value = value.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    value = "\n".join(re.sub(r"[ \t]+", " ", line).rstrip() for line in value.split("\n"))
    return value.strip()


def parse_document(path: Path) -> ParsedDocument:
    extension = path.suffix.lower()
    warnings: list[str] = []
    page_count = paragraph_count = table_count = None
    if extension == ".txt":
        text = path.read_text(encoding="utf-8-sig")
        paragraph_count = len(text.splitlines())
    elif extension == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(path)
        if reader.is_encrypted:
            raise ValueError("Encrypted PDF files are not supported")
        page_count = len(reader.pages)
        text = "\n\n".join(page.extract_text() or "" for page in reader.pages)
        if not text.strip():
            return ParsedDocument("", page_count, None, None, "ocr_required", ["PDF contains no extractable text; OCR is required."])
    elif extension == ".docx":
        from docx import Document
        document = Document(path)
        paragraphs = [paragraph.text for paragraph in document.paragraphs]
        tables = [" | ".join(cell.text for cell in row.cells) for table in document.tables for row in table.rows]
        text = "\n".join(paragraphs + tables)
        paragraph_count = len(document.paragraphs)
        table_count = len(document.tables)
    else:
        raise ValueError("Unsupported document extension")
    normalized = normalize_text(text)
    if not normalized:
        raise ValueError("Document contains no extractable text")
    if len(normalized) > get_settings().max_extracted_text_chars:
        raise ValueError("Extracted text exceeds the configured limit")
    return ParsedDocument(normalized, page_count, paragraph_count, table_count, "parsed", warnings)
