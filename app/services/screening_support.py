"""Small, authorization-neutral helpers for employer screening summaries.

The caller must already have enforced the employer's active application scope.
These helpers only project persisted profile and extraction evidence; they do
not infer identity or fabricate missing values.
"""

from __future__ import annotations

from collections.abc import Iterable

from app.models import Application, CandidateProfile, Resume, ResumeExtraction
from app.storage.resume_storage import resolve_storage_path


def _values(data: dict, label: str) -> list[str]:
    fields = data.get("fields") if isinstance(data.get("fields"), dict) else {}
    raw = fields.get(label, [])
    if not isinstance(raw, list):
        raw = [raw]
    values = [str(item).strip() for item in raw if item is not None and str(item).strip()]
    noise = {
        "DESIGNATION": {"ready", "completed", "pending", "processing", "failed", "review_required", "applications", "and", "integrated", "level"},
        "EXPERIENCE": {"and", "level", "applications"},
        "DEGREE": {"level", "and", "in", "time in"},
    }
    values = [value for value in values if value.casefold() not in noise.get(label, set())]
    if label == "DESIGNATION":
        values = [value for value in values if value.casefold() not in noise["DESIGNATION"]]
    if values:
        return values
    entities = data.get("entities") if isinstance(data.get("entities"), list) else []
    values = [str(item.get("text")).strip() for item in entities if isinstance(item, dict) and item.get("label") == label and item.get("text")]
    if label == "DESIGNATION":
        values = [value for value in values if value.casefold() not in noise["DESIGNATION"]]
    return values


def _unique(values: Iterable[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        key = value.casefold()
        if key not in seen:
            seen.add(key)
            result.append(value)
    return result


def extraction_summary(extraction: ResumeExtraction | None) -> dict:
    data = extraction.extracted_data if extraction and isinstance(extraction.extracted_data, dict) else {}
    skills = data.get("skills") if isinstance(data.get("skills"), list) else []
    skill_names = _unique(
        str(item.get("canonical_name") or item.get("skill_id"))
        for item in skills
        if isinstance(item, dict)
        and item.get("positive_claim") is True
        and item.get("status") in {"applied", "experienced", "familiar"}
        and (item.get("canonical_name") or item.get("skill_id"))
    )
    skill_ids = _unique(
        str(item.get("skill_id"))
        for item in skills
        if isinstance(item, dict)
        and item.get("positive_claim") is True
        and item.get("status") in {"applied", "experienced", "familiar"}
        and item.get("skill_id")
    )
    experience = _values(data, "EXPERIENCE")
    evidence = [
        {"label": label, "text": text}
        for label in ("DESIGNATION", "DEGREE", "EXPERIENCE")
        for text in _values(data, label)[:3]
    ]
    return {
        "professional_title": (_values(data, "DESIGNATION") or [None])[0],
        "education": (_values(data, "DEGREE") or [None])[0],
        "experience": experience[0] if experience else None,
        "skills": skill_names,
        "skill_ids": skill_ids,
        "evidence": evidence,
        "extraction_status": extraction.resume.extraction_status if extraction and extraction.resume else None,
    }


def candidate_details(profile: CandidateProfile | None, resume: Resume | None, extraction: ResumeExtraction | None) -> dict:
    summary = extraction_summary(extraction)
    data = extraction.extracted_data if extraction and isinstance(extraction.extracted_data, dict) else {}
    name = profile.display_name if profile and profile.display_name else ((_values(data, "NAME") or _values(data, "PERSON") or [None])[0])
    if resume is not None and not summary["skills"]:
        persisted_skills = [
            link.skill.canonical_name
            for link in getattr(resume, "skills", [])
            if getattr(link, "skill", None) is not None and link.status in {"applied", "experienced", "familiar"}
        ]
        summary["skills"] = _unique(persisted_skills)
        summary["skill_ids"] = _unique(
            str(link.skill.skill_key)
            for link in getattr(resume, "skills", [])
            if getattr(link, "skill", None) is not None and link.status in {"applied", "experienced", "familiar"}
        )
    storage_available = False
    if resume is not None and getattr(resume, "storage_uri", None):
        try:
            resolve_storage_path(resume.storage_uri)
            storage_available = True
        except (FileNotFoundError, OSError):
            storage_available = False
    return {
        "name": name,
        "professional_title": summary["professional_title"],
        "education": summary["education"],
        "experience": summary["experience"],
        "skills": summary["skills"],
        "skill_ids": summary["skill_ids"],
        "evidence": summary["evidence"],
        "resume_id": str(resume.id) if resume else None,
        "resume_filename": resume.original_filename if resume else None,
        "resume_available": storage_available and extraction is not None,
        "extraction_status": summary["extraction_status"],
    }


def application_details(application: Application) -> dict:
    resume = application.resume
    extraction = resume.extraction if resume else None
    profile = application.candidate
    return candidate_details(profile, resume, extraction)
