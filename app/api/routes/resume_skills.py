from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models import Resume, ResumeSkill, User
from app.schemas.skill import ExtractionResponse
from app.services.skill_service import analyze_text, persist_resume_skills, resume_text, sync_taxonomy

router = APIRouter(prefix="/api/v1/resumes", tags=["resume-skills"])


def owned_resume(resume_id: UUID, user: User, session: Session) -> Resume:
    if user.role != "candidate" or user.candidate_profile is None:
        raise HTTPException(status_code=403, detail="Candidate ownership is required")
    resume = session.scalar(select(Resume).where(Resume.id == resume_id, Resume.candidate_id == user.candidate_profile.id))
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume


@router.post("/{resume_id}/skills/extract", response_model=ExtractionResponse)
def extract_resume_skills(resume_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    resume = owned_resume(resume_id, user, session)
    try:
        _, text = resume_text(session, resume.id)
    except LookupError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    sync_taxonomy(session)
    result = analyze_text(text, mode="hybrid", document_type="resume")
    persist_resume_skills(session, resume, result)
    resume.extraction_status = "skills_extracted"
    session.flush()
    return ExtractionResponse(resource_id=resume.id, status="completed", result=result)


@router.get("/{resume_id}/skills")
def get_resume_skills(resume_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    resume = owned_resume(resume_id, user, session)
    rows = list(session.scalars(select(ResumeSkill).where(ResumeSkill.resume_id == resume.id)).all())
    return [{"skill_id": row.skill_id, "status": row.status, "evidence": row.evidence} for row in rows]
