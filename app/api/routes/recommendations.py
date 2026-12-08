from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models import Application, Job, JobRecommendation, JobSkill, Resume, ResumeExtraction, Skill, User
from app.schemas.recommendation import RecommendationGenerateRequest, RecommendationList, RecommendationRead
from app.services.recommendation_service import generate_recommendations

router = APIRouter(prefix="/api/v1", tags=["recommendations"])


def owned_resume(resume_id: UUID, user: User, session: Session) -> Resume:
    if user.role != "candidate" or user.candidate_profile is None:
        raise HTTPException(status_code=403, detail="Candidate ownership is required")
    resume = session.scalar(select(Resume).where(Resume.id == resume_id, Resume.candidate_id == user.candidate_profile.id))
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume


@router.post("/resumes/{resume_id}/recommendations/generate", response_model=RecommendationList, status_code=201)
def generate_resume_recommendations(resume_id: UUID, payload: RecommendationGenerateRequest | None = None, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    payload = payload or RecommendationGenerateRequest()
    resume = owned_resume(resume_id, user, session)
    extraction = session.scalar(select(ResumeExtraction).where(ResumeExtraction.resume_id == resume.id))
    if extraction is None or not extraction.extracted_text:
        raise HTTPException(status_code=409, detail="Resume must be extracted before recommendations can be generated")
    statement = select(Job).where(Job.status == "published")
    if payload.location:
        statement = statement.where(Job.location.ilike(f"%{payload.location}%"))
    if payload.employment_type:
        statement = statement.where(Job.employment_type == payload.employment_type)
    if payload.title:
        statement = statement.where(Job.title.ilike(f"%{payload.title}%"))
    jobs = list(session.scalars(statement.order_by(Job.id)).all())
    job_rows = []
    for job in jobs:
        skills = []
        for row in session.execute(select(JobSkill, Skill).join(Skill, Skill.id == JobSkill.skill_id).where(JobSkill.job_id == job.id)).all():
            link, skill = row
            skills.append({"skill_key": skill.skill_key, "canonical_name": skill.canonical_name, "requirement_type": link.requirement_type, "verification_status": link.verification_status})
        job_rows.append({"job_id": job.id, "employer_id": job.employer_id, "title": job.title, "description": job.description, "location": job.location, "employment_type": job.employment_type, "content_version": job.content_version, "skills": skills})
    try:
        result = generate_recommendations(extraction.extracted_text, job_rows, payload.top_k)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Recommendations could not be generated with local artifacts") from exc
    previous = session.scalars(select(JobRecommendation).where(JobRecommendation.resume_id == resume.id, JobRecommendation.stale.is_(False))).all()
    for old in previous:
        old.stale = True
        old.stale_reason = "Superseded by a newer recommendation run"
    applied_ids = {row.job_id for row in session.scalars(select(Application).where(Application.candidate_id == user.candidate_profile.id)).all()}
    records = []
    for item in result["jobs"]:
        job = next(row for row in job_rows if str(row["job_id"]) == item["job_id"])
        item["previously_applied"] = job["job_id"] in applied_ids
        record = JobRecommendation(candidate_id=user.candidate_profile.id, resume_id=resume.id, job_id=job["job_id"], run_id=result["run_id"], rank=item["rank"], model_version=result["model_version"], output=item, review_status="review_required", resume_version=resume.content_version, job_version=job["content_version"], catalog_version=result["catalog_version"], stale=False)
        session.add(record)
        records.append(record)
    session.flush()
    return RecommendationList(items=records, total=len(records), offset=0, limit=payload.top_k, run_id=result["run_id"])


@router.get("/resumes/{resume_id}/recommendations", response_model=RecommendationList)
def list_resume_recommendations(resume_id: UUID, offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    resume = owned_resume(resume_id, user, session)
    query = select(JobRecommendation).join(Job, Job.id == JobRecommendation.job_id).where(JobRecommendation.resume_id == resume.id, Job.status == "published").order_by(JobRecommendation.created_at.desc(), JobRecommendation.rank)
    rows = list(session.scalars(query.offset(offset).limit(limit)).all())
    total = session.scalar(select(func.count()).select_from(JobRecommendation).join(Job, Job.id == JobRecommendation.job_id).where(JobRecommendation.resume_id == resume.id, Job.status == "published")) or 0
    run_id = rows[0].run_id if rows else None
    return RecommendationList(items=rows, total=total, offset=offset, limit=limit, run_id=run_id)


@router.get("/recommendations/{recommendation_id}", response_model=RecommendationRead)
def get_recommendation(recommendation_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    row = session.get(JobRecommendation, recommendation_id)
    if row is None or user.role != "candidate" or user.candidate_profile is None or row.candidate_id != user.candidate_profile.id:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    job = session.get(Job, row.job_id)
    if job is None or job.status != "published":
        raise HTTPException(status_code=404, detail="Recommendation is no longer active")
    return row
