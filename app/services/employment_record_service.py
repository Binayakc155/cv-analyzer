from __future__ import annotations

import re
from datetime import date, datetime, timezone
from typing import Any

DATE_RE = re.compile(r"(?P<value>(?:19|20)\d{2}(?:[-/]\d{1,2})?|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+(?:19|20)\d{2})", re.I)
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")


def _year(value: str) -> int | None:
    match = YEAR_RE.search(value)
    return int(match.group()) if match else None


def _dates(text: str) -> list[dict[str, Any]]:
    return [{"value": m.group("value"), "year": _year(m.group("value")), "start": m.start(), "end": m.end()} for m in DATE_RE.finditer(text)]


def prepare_employment_records(extracted: dict, reference_date: datetime | None = None) -> dict:
    """Prepare conservative records; relationships are never inferred as fact."""
    text = str(extracted.get("extracted_text") or extracted.get("text") or "")
    entities = extracted.get("entities") or []
    fields = extracted.get("fields") or {}
    reference = reference_date or datetime.now(timezone.utc)
    dates = _dates(text)
    companies = [e for e in entities if e.get("label") == "COMPANY"]
    designations = [e for e in entities if e.get("label") == "DESIGNATION"]
    experience_claims = [e for e in entities if e.get("label") == "EXPERIENCE"]
    records: list[dict[str, Any]] = []
    for index, company in enumerate(companies):
        nearby = [d for d in dates if abs(d["start"] - company.get("start", 0)) <= 300]
        start = nearby[0] if nearby else None
        end = nearby[1] if len(nearby) > 1 else None
        records.append({
            "company": company.get("text"),
            "designation": designations[index].get("text") if index < len(designations) else None,
            "start_date": start,
            "end_date": end,
            "claimed_years": None,
            "source_evidence": text[max(0, company.get("start", 0) - 120): min(len(text), company.get("end", 0) + 180)],
            "character_offsets": {"start": company.get("start"), "end": company.get("end")},
            "evidence_quality": "ambiguous_relationship" if not start or not end else "model_assisted",
            "review_status": "review_required",
        })
    if not records and experience_claims:
        records.append({
            "company": None, "designation": None, "start_date": None, "end_date": None,
            "claimed_years": experience_claims[0].get("text"),
            "source_evidence": experience_claims[0].get("text"),
            "character_offsets": {"start": experience_claims[0].get("start"), "end": experience_claims[0].get("end")},
            "evidence_quality": "resume_wide_claim", "review_status": "review_required",
        })
    return {"records": records, "reference_date": reference.isoformat(), "date_parser": "year_or_month_year_conservative_v1", "warnings": ["Employment relationships and resume-wide claims require human verification."]}
