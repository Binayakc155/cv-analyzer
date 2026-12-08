from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models import Application, EmployerProfile, Job, RankingResult, RankingRun, Report, Resume, ResumeExtraction, User
from app.schemas.application import ApplicationCreate, ApplicationRead

router = APIRouter(prefix="/api/v1/applications", tags=["applications"])
job_router = APIRouter(prefix="/api/v1/jobs", tags=["applications"])


def candidate_application(app_id: UUID, user: User, session: Session) -> Application:
    if user.role != "candidate" or user.candidate_profile is None:
        raise HTTPException(status_code=403, detail="Candidate ownership is required")
    row = session.scalar(select(Application).where(Application.id == app_id, Application.candidate_id == user.candidate_profile.id))
    if row is None:
        raise HTTPException(status_code=404, detail="Application not found")
    return row


@router.post("", response_model=ApplicationRead, status_code=201)
def create_application(payload: ApplicationCreate, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    if user.role != "candidate" or user.candidate_profile is None:
        raise HTTPException(status_code=403, detail="Only candidates may apply")
    job = session.scalar(select(Job).where(Job.id == payload.job_id, Job.status == "published"))
    resume = session.scalar(select(Resume).where(Resume.id == payload.resume_id, Resume.candidate_id == user.candidate_profile.id))
    extraction = session.scalar(select(ResumeExtraction).where(ResumeExtraction.resume_id == payload.resume_id))
    if job is None or resume is None:
        raise HTTPException(status_code=404, detail="Published job or owned resume not found")
    if extraction is None or not extraction.extracted_text:
        raise HTTPException(status_code=409, detail="Resume must be extracted before it can be shared")
    existing = session.scalar(select(Application).where(Application.candidate_id == user.candidate_profile.id, Application.job_id == job.id))
    if existing and existing.status != "withdrawn":
        raise HTTPException(status_code=409, detail="An active application already exists")
    now = datetime.now(timezone.utc)
    if existing:
        existing.resume_id = resume.id
        existing.status = "submitted"
        existing.shared_at = now
        existing.withdrawn_at = None
        existing.human_review_status = "pending"
        session.flush()
        return existing
    row = Application(candidate_id=user.candidate_profile.id, job_id=job.id, resume_id=resume.id, status="submitted", human_review_status="pending", shared_at=now)
    session.add(row)
    session.flush()
    return row


@router.get("", response_model=list[ApplicationRead])
def list_applications(offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    if user.role == "candidate" and user.candidate_profile is not None:
        statement = select(Application).where(Application.candidate_id == user.candidate_profile.id)
    elif user.role == "employer" and user.employer_profile is not None:
        statement = select(Application).join(Job, Job.id == Application.job_id).where(Job.employer_id == user.employer_profile.id)
    else:
        raise HTTPException(status_code=403, detail="Application access is not available for this role")
    return list(session.scalars(statement.order_by(Application.created_at.desc()).offset(offset).limit(limit)).all())


@router.get("/{application_id}", response_model=ApplicationRead)
def get_application(application_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    if user.role == "candidate" and user.candidate_profile is not None:
        row = session.scalar(select(Application).where(Application.id == application_id, Application.candidate_id == user.candidate_profile.id))
    elif user.role == "employer" and user.employer_profile is not None:
        row = session.scalar(select(Application).join(Job, Job.id == Application.job_id).where(Application.id == application_id, Job.employer_id == user.employer_profile.id))
    else:
        row = None
    if row is None:
        raise HTTPException(status_code=404, detail="Application not found")
    return row


@router.post("/{application_id}/withdraw", response_model=ApplicationRead)
def withdraw_application(application_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    row = candidate_application(application_id, user, session)
    if row.status != "withdrawn":
        row.status = "withdrawn"
        row.withdrawn_at = datetime.now(timezone.utc)
        row.human_review_status = "withdrawn"
        runs = session.scalars(select(RankingRun).where(RankingRun.job_id == row.job_id)).all()
        for run in runs:
            run.status = "stale"
            result = session.scalar(select(RankingResult).where(RankingResult.ranking_run_id == run.id, RankingResult.application_id == row.id))
            if result:
                result.rank = 0
                result.score = None
                result.output = {**result.output, "status": "withdrawn", "review_required": True}
        employer_report_owner = session.scalar(select(User.id).join(EmployerProfile, EmployerProfile.user_id == User.id).where(EmployerProfile.id == session.scalar(select(Job.employer_id).where(Job.id == row.job_id))))
        for report in session.scalars(select(Report).where(Report.owner_user_id == employer_report_owner, Report.stale.is_(False))).all():
            application_ids = report.authorization_scope.get("application_ids", [])
            if str(row.id) in {str(value) for value in application_ids}:
                report.stale = True
                report.stale_reason = "Application sharing was withdrawn"
    session.flush()
    return row


@job_router.get("/{job_id}/applications", response_model=list[ApplicationRead])
def list_job_applications(job_id: UUID, offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    if user.role != "employer" or user.employer_profile is None:
        raise HTTPException(status_code=403, detail="Employer ownership is required")
    job = session.scalar(select(Job).where(Job.id == job_id, Job.employer_id == user.employer_profile.id))
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return list(session.scalars(select(Application).where(Application.job_id == job.id).order_by(Application.created_at.desc()).offset(offset).limit(limit)).all())
