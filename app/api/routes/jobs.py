import importlib.util
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models import EmployerProfile, Job, JobRecommendation, JobSkill, LearningRoadmap, RankingRun, Report, SkillGapResult, User
from app.schemas.skill import ExtractionResponse, JobCreateRequest, JobRead, JobRequirementReview, JobUpdateRequest
from app.services.skill_service import analyze_text, persist_job_requirements, sync_taxonomy

router = APIRouter(prefix="/api/v1/jobs", tags=["jobs"])


def employer_only(user: User) -> EmployerProfile:
    if user.role != "employer" or user.employer_profile is None:
        raise HTTPException(status_code=403, detail="Employer ownership is required")
    return user.employer_profile


def owned_job(job_id: UUID, user: User, session: Session) -> Job:
    profile = employer_only(user)
    job = session.scalar(select(Job).where(Job.id == job_id, Job.employer_id == profile.id))
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("", response_model=JobRead, status_code=201)
def create_job(payload: JobCreateRequest, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    profile = employer_only(user)
    job = Job(employer_id=profile.id, title=payload.title, description=payload.description, location=payload.location, employment_type=payload.employment_type, status=payload.status)
    session.add(job)
    session.flush()
    return job


@router.get("", response_model=list[JobRead])
def list_jobs(offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    if user.role == "employer" and user.employer_profile is not None:
        statement = select(Job).where(Job.employer_id == user.employer_profile.id)
    elif user.role == "candidate":
        statement = select(Job).where(Job.status == "published")
    else:
        raise HTTPException(status_code=403, detail="Job access is not available for this role")
    return list(session.scalars(statement.order_by(Job.created_at.desc()).offset(offset).limit(limit)).all())


@router.get("/{job_id}", response_model=JobRead)
def get_job(job_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    job = session.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    if user.role == "employer" and user.employer_profile and job.employer_id == user.employer_profile.id:
        return job
    if user.role == "candidate" and job.status == "published":
        return job
    raise HTTPException(status_code=404, detail="Job not found")


@router.patch("/{job_id}", response_model=JobRead)
def update_job(job_id: UUID, payload: JobUpdateRequest, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    job = owned_job(job_id, user, session)
    changed = payload.model_dump(exclude_unset=True)
    for key, value in changed.items():
        setattr(job, key, value)
    if changed:
        job.content_version += 1
        session.query(JobSkill).filter(JobSkill.job_id == job.id).delete(synchronize_session=False)
        for ranking_run in session.scalars(select(RankingRun).where(RankingRun.job_id == job.id, RankingRun.status != "stale")).all():
            ranking_run.status = "stale"
        for recommendation in session.scalars(select(JobRecommendation).where(JobRecommendation.job_id == job.id, JobRecommendation.stale.is_(False))).all():
            recommendation.stale = True
            recommendation.stale_reason = "Job content or publication state changed"
        for gap in session.scalars(select(SkillGapResult).where(SkillGapResult.job_id == job.id, SkillGapResult.stale.is_(False))).all():
            gap.stale = True
            gap.stale_reason = "Job content or publication state changed"
        for roadmap in session.scalars(select(LearningRoadmap).where(LearningRoadmap.job_id == job.id, LearningRoadmap.stale.is_(False))).all():
            roadmap.stale = True
            roadmap.stale_reason = "Job content or publication state changed"
        for report in session.scalars(select(Report).where(Report.owner_user_id == user.id, Report.stale.is_(False))).all():
            if str(report.source_ids.get("job_id")) == str(job.id) or str(job.id) in [str(value) for value in report.source_ids.get("job_ids", [])]:
                report.stale = True
                report.stale_reason = "Job content or publication state changed"
    session.flush()
    return job


@router.delete("/{job_id}", status_code=204)
def delete_job(job_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    job = owned_job(job_id, user, session)
    session.delete(job)


@router.post("/{job_id}/skills/extract", response_model=ExtractionResponse)
def extract_job_requirements(job_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    job = owned_job(job_id, user, session)
    sync_taxonomy(session)
    skill_result = analyze_text(job.description, mode="fast", document_type="job_description")
    path = Path(__file__).resolve().parents[3] / "models/jd_requirements_v1/requirements.py"
    spec = importlib.util.spec_from_file_location("phase12f_requirements", path)
    if spec is None or spec.loader is None:
        raise HTTPException(status_code=500, detail="Requirement classifier is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    requirements = []
    for item in skill_result["evidence"]:
        if item.get("skill_id"):
            category = module.classify(job.description, item["start"], item["end"])
            requirements.append({"skill_id": item["skill_id"], "canonical_name": item["canonical_name"], "category": category, "evidence": item["term"], "start": item["start"], "end": item["end"], "review_required": category == "unspecified"})
    result = {"model_version": "jd_requirements_v1", "requirements": requirements, "review_required": True, "prototype_only": True, "warnings": ["Requirement categories are research-prototype outputs and require review"]}
    persist_job_requirements(session, job, result)
    job.extraction_data = result
    session.flush()
    return ExtractionResponse(resource_id=job.id, status="completed", result=result)


@router.get("/{job_id}/skills")
def get_job_skills(job_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    job = get_job(job_id, user, session)
    rows = list(session.scalars(select(JobSkill).where(JobSkill.job_id == job.id)).all())
    return [{"id": row.id, "skill_id": row.skill_id, "canonical_name": row.skill.canonical_name if row.skill else None, "requirement_type": row.requirement_type, "verification_status": row.verification_status} for row in rows]


@router.patch("/{job_id}/skills/{job_skill_id}")
def review_job_skill(job_id: UUID, job_skill_id: UUID, payload: JobRequirementReview, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    job = owned_job(job_id, user, session)
    row = session.scalar(select(JobSkill).where(JobSkill.id == job_skill_id, JobSkill.job_id == job.id))
    if row is None:
        raise HTTPException(status_code=404, detail="Job requirement not found")
    if payload.verification_status == "confirmed" and payload.requirement_type is None and row.requirement_type not in {"mandatory", "preferred", "optional"}:
        raise HTTPException(status_code=422, detail="Choose mandatory, preferred or optional before confirming this requirement")
    if payload.requirement_type is not None:
        row.requirement_type = payload.requirement_type
    row.verification_status = payload.verification_status
    session.flush()
    return {"id": row.id, "skill_id": row.skill_id, "canonical_name": row.skill.canonical_name if row.skill else None, "requirement_type": row.requirement_type, "verification_status": row.verification_status}
