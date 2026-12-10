from __future__ import annotations

import re
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.config import settings
from app.database.session import get_db
from app.models import Application, EmployerProfile, Job, JobSkill, Resume, ResumeExtraction, Skill, User
from app.schemas.experimental import ExperimentalIntegrityRequest, ExperimentalRankingRequest, ExperimentalScreeningRequest
from app.services.experimental_core_ai_service import ExperimentalFeatureDisabled, ExperimentalInputError, ExperimentalCoreAIService


router = APIRouter(prefix="/api/v1/experimental/core-ai", tags=["experimental-core-ai"])
_service = ExperimentalCoreAIService()


def _candidate_only(user: User) -> None:
    if user.role != "candidate" or user.candidate_profile is None:
        raise HTTPException(status_code=403, detail="Candidate ownership is required")


def _resume_fields(extraction: ResumeExtraction) -> dict:
    data = extraction.extracted_data or {}
    fields = data.get("fields") or {}
    entities = data.get("entities") or []

    def field_values(label: str) -> list[str]:
        direct = fields.get(label) or []
        if direct:
            return [str(value) for value in direct if str(value).strip()]
        return [str(item.get("text")) for item in entities if item.get("label") == label and str(item.get("text") or "").strip()]

    years = None
    for value in field_values("EXPERIENCE"):
        match = re.search(r"\d+(?:\.\d+)?", value)
        if match:
            years = float(match.group())
            break
    skill_rows = data.get("skills") or []
    skills = [row.get("canonical_name") or row.get("skill_id") for row in skill_rows if row.get("positive_claim") and row.get("status") in {"applied", "experienced", "familiar"}]
    return {"skills": [value for value in skills if value], "years_experience": years, "education": (field_values("DEGREE") or [None])[0], "certifications": field_values("CERTIFICATION"), "projects": field_values("PROJECT"), "role": (field_values("DESIGNATION") or [None])[0], "evidence": entities}


def _job_fields(job: Job, session: Session) -> dict:
    extracted = job.extraction_data or {}
    requirements = extracted.get("requirements") or []
    mandatory = [row.get("canonical_name") or row.get("skill_id") for row in requirements if row.get("category") == "mandatory"]
    preferred = [row.get("canonical_name") or row.get("skill_id") for row in requirements if row.get("category") == "preferred"]
    if not requirements:
        rows = list(session.execute(select(JobSkill, Skill).join(Skill, Skill.id == JobSkill.skill_id).where(JobSkill.job_id == job.id)).all())
        mandatory = [skill.canonical_name for job_skill, skill in rows if job_skill.requirement_type == "mandatory"]
        preferred = [skill.canonical_name for job_skill, skill in rows if job_skill.requirement_type == "preferred"]
    return {"job_id": str(job.id), "job_title": job.title, "mandatory_skills": [value for value in mandatory if value], "preferred_skills": [value for value in preferred if value], "required_certifications": [], "projects_required": []}


def _error(exc: Exception) -> HTTPException:
    if isinstance(exc, ExperimentalFeatureDisabled):
        return HTTPException(status_code=404, detail="Experimental core AI integration is disabled")
    if isinstance(exc, ExperimentalInputError):
        return HTTPException(status_code=422, detail=str(exc))
    return HTTPException(status_code=503, detail="Experimental model integration is unavailable")


@router.post("/screening/preview")
def screening_preview(payload: ExperimentalScreeningRequest, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    _candidate_only(user)
    resume = session.scalar(select(Resume).where(Resume.id == payload.resume_id, Resume.candidate_id == user.candidate_profile.id))
    job = session.scalar(select(Job).where(Job.id == payload.job_id, Job.status == "published"))
    extraction = session.scalar(select(ResumeExtraction).where(ResumeExtraction.resume_id == payload.resume_id))
    if resume is None or job is None:
        raise HTTPException(status_code=404, detail="Accessible resume or published job not found")
    if extraction is None or not extraction.extracted_text:
        raise HTTPException(status_code=409, detail="Resume must be extracted before experimental screening")
    try:
        return _service.screen_resume_job(extraction.extracted_text, job.description, resume_fields=_resume_fields(extraction), job_fields=_job_fields(job, session), candidate_id=str(resume.candidate_id), job_id=str(job.id))
    except Exception as exc:
        raise _error(exc) from exc


@router.post("/integrity/preview")
def integrity_preview(payload: ExperimentalIntegrityRequest, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    resume = session.get(Resume, payload.resume_id)
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found")
    if user.role == "candidate" and user.candidate_profile is not None and resume.candidate_id == user.candidate_profile.id:
        pass
    elif user.role == "employer" and user.employer_profile is not None and payload.application_id is not None:
        application = session.scalar(select(Application).join(Job, Job.id == Application.job_id).where(Application.id == payload.application_id, Application.resume_id == resume.id, Application.status == "submitted", Job.employer_id == user.employer_profile.id))
        if application is None:
            raise HTTPException(status_code=403, detail="Active authorized application is required")
    else:
        raise HTTPException(status_code=403, detail="Explicit resume sharing or candidate ownership is required")
    extraction = session.scalar(select(ResumeExtraction).where(ResumeExtraction.resume_id == resume.id))
    if extraction is None or not extraction.extracted_text:
        raise HTTPException(status_code=409, detail="Resume must be extracted before experimental integrity analysis")
    try:
        return _service.analyze_integrity(extraction.extracted_text, document_id=str(resume.id))
    except Exception as exc:
        raise _error(exc) from exc


@router.post("/ranking/{job_id}")
def experimental_ranking(job_id: UUID, payload: ExperimentalRankingRequest, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    if user.role != "employer" or user.employer_profile is None:
        raise HTTPException(status_code=403, detail="Employer ownership is required")
    job = session.scalar(select(Job).where(Job.id == job_id, Job.employer_id == user.employer_profile.id))
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    applications = list(session.scalars(select(Application).where(Application.job_id == job.id, Application.status == "submitted").order_by(Application.created_at.asc())).all())
    candidates = []
    for application in applications:
        extraction = session.scalar(select(ResumeExtraction).where(ResumeExtraction.resume_id == application.resume_id))
        if extraction is None or not extraction.extracted_text:
            candidates.append({"candidate_id": str(application.candidate_id), "text": "", "resume_fields": {}})
            continue
        candidates.append({"candidate_id": str(application.candidate_id), "text": extraction.extracted_text, "resume_fields": _resume_fields(extraction)})
    candidates = [row for row in candidates if row["text"].strip()]
    try:
        return _service.rank_candidates(job.description, candidates, job_fields=_job_fields(job, session), top_k=payload.top_k) if candidates else {"job_id": str(job.id), "candidates": [], "top_k": payload.top_k, "review_required": True, "production_qualified": False, "independent_evaluation_completed": False, "warnings": ["No active applications with extracted resume text were available."]}
    except Exception as exc:
        raise _error(exc) from exc
