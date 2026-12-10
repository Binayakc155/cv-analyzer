from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class EmploymentInterval:
    company: str | None
    start_year: int | None
    end_year: int | None
    evidence: str
    uncertain: bool = False


def parse_employment_intervals(text: str) -> list[EmploymentInterval]:
    """Extract only explicit year ranges; missing relations remain unknown."""
    intervals = []
    for match in re.finditer(r"(?P<start>(?:19|20)\d{2})\s*(?:-|to|–)\s*(?P<end>(?:19|20)\d{2}|present|current)", text, re.I):
        end = None if match.group("end").lower() in {"present", "current"} else int(match.group("end"))
        prefix = text[max(0, match.start() - 80):match.start()].strip()
        intervals.append(EmploymentInterval(None, int(match.group("start")), end, match.group(0), uncertain=end is None))
    return intervals


def merge_intervals(intervals: list[EmploymentInterval]) -> list[EmploymentInterval]:
    """Merge only adjacent intervals with the same explicit company identity."""
    ordered = sorted(intervals, key=lambda item: (item.company or "", item.start_year or 9999))
    merged: list[EmploymentInterval] = []
    for item in ordered:
        if merged and merged[-1].company == item.company and merged[-1].end_year is not None and item.start_year is not None and item.start_year <= merged[-1].end_year + 1:
            previous = merged[-1]
            merged[-1] = EmploymentInterval(previous.company, previous.start_year, max(previous.end_year or 0, item.end_year or 0) or None, previous.evidence + "; " + item.evidence, previous.uncertain or item.uncertain)
        else:
            merged.append(item)
    return merged


EDUCATION_LEVELS = {"high school": 0, "ba": 1, "bsc": 1, "bachelor": 1, "msc": 2, "mba": 2, "master": 2, "phd": 3}


def education_match(candidate: str | None, required: str | None) -> dict[str, Any]:
    if not candidate or not required:
        return {"value": None, "status": "unknown", "evidence": []}
    left, right = EDUCATION_LEVELS.get(candidate.lower()), EDUCATION_LEVELS.get(required.lower())
    if left is None or right is None:
        return {"value": None, "status": "unknown", "evidence": [candidate, required]}
    return {"value": float(left >= right), "status": "observed", "evidence": [candidate, required]}


def set_match(candidate: list[str] | tuple[str, ...], required: list[str] | tuple[str, ...]) -> dict[str, Any]:
    have = {str(value).strip().lower() for value in candidate if str(value).strip()}
    need = {str(value).strip().lower() for value in required if str(value).strip()}
    if not need:
        return {"value": None, "status": "not_stated", "matched": [], "unmatched": []}
    return {"value": len(have & need) / len(need), "status": "observed", "matched": sorted(have & need), "unmatched": sorted(need - have)}


class StructuredIntelligence:
    """Research adapter for explicit structured evidence and local O*NET context."""

    version = "structured_intelligence_v1"

    def __init__(self, onet_related_csv: Path | None = None):
        self.related: dict[str, set[str]] = {}
        if onet_related_csv and onet_related_csv.exists():
            with onet_related_csv.open(encoding="utf-8-sig", newline="") as handle:
                for row in csv.DictReader(handle):
                    self.related.setdefault(row["Title"].strip().lower(), set()).add(row["Related Title"].strip().lower())

    def analyze(self, resume: dict[str, Any], job: dict[str, Any]) -> dict[str, Any]:
        resume_text = str(resume.get("resume_text") or "")
        job_text = str(job.get("job_text") or "")
        intervals = parse_employment_intervals(resume_text)
        role, title = str(resume.get("role") or ""), str(job.get("job_title") or "")
        transferable = sorted(self.related.get(role.lower(), set()) & {title.lower()}) if role and title else []
        return {
            "version": self.version,
            "experience": {"intervals": [item.__dict__ for item in merge_intervals(intervals)], "value": resume.get("years_experience") if resume.get("years_experience") is not None and job.get("required_years") is not None else None},
            "education": education_match(resume.get("education"), job.get("required_education")),
            "certification": set_match(resume.get("certifications") or [], job.get("certifications") or []),
            "project": set_match(resume.get("projects") or [], job.get("projects") or []),
            "transferable_skill": {"status": "observed_reference" if transferable else "unknown", "matched_occupations": transferable},
            "ner": {"status": "not_requested", "source": "models/ner_pipeline_v1/pipeline.py", "note": "Relationships are not inferred by the existing NER pipeline."},
            "requirement_classification": {"status": "not_requested", "source": "models/jd_requirements_v1/requirements.py", "evidence": job_text[:0]},
            "review_required": True,
        }

