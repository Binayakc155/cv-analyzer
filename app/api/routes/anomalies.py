from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models import AnomalyResult, Application, Job, Resume, ResumeExtraction, User
from app.schemas.anomaly import AnomalyAnalyzeRequest, AnomalyList, AnomalyRead
from app.services.anomaly_service import analyze_extraction

router = APIRouter(prefix="/api/v1", tags=["anomalies"])


def authorized_resume(resume_id: UUID, application_id: UUID | None, user: User, session: Session) -> tuple[Resume, Application | None]:
    resume = session.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found")
    if user.role == "candidate" and user.candidate_profile is not None and resume.candidate_id == user.candidate_profile.id:
        return resume, None
    if user.role != "employer" or user.employer_profile is None or application_id is None:
        raise HTTPException(status_code=403, detail="Explicit resume sharing is required")
    application = session.scalar(select(Application).join(Job, Job.id == Application.job_id).where(Application.id == application_id, Application.resume_id == resume.id, Application.status == "submitted", Job.employer_id == user.employer_profile.id))
    if application is None:
        raise HTTPException(status_code=403, detail="Active authorized application is required")
    return resume, application


@router.post("/resumes/{resume_id}/anomalies/analyze", response_model=AnomalyRead, status_code=201)
def analyze_resume_anomalies(resume_id: UUID, payload: AnomalyAnalyzeRequest | None = None, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    payload = payload or AnomalyAnalyzeRequest()
    resume, application = authorized_resume(resume_id, payload.application_id, user, session)
    extraction = session.scalar(select(ResumeExtraction).where(ResumeExtraction.resume_id == resume.id))
    if extraction is None or not extraction.extracted_text:
        raise HTTPException(status_code=409, detail="Resume must be extracted before inconsistency analysis")
    extracted = dict(extraction.extracted_data or {})
    extracted["extracted_text"] = extraction.extracted_text
    try:
        output = analyze_extraction(extracted, payload.reference_date)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Inconsistency analysis could not be completed with local artifacts") from exc
    previous = session.scalars(select(AnomalyResult).where(AnomalyResult.resume_id == resume.id, AnomalyResult.stale.is_(False))).all()
    for row in previous:
        row.stale = True
        row.stale_reason = "Superseded by a newer analysis"
    result = AnomalyResult(resume_id=resume.id, application_id=application.id if application else None, model_version="anomaly_final_v1_rule_primary_autoencoder_experimental", flags=output, review_status="review_required", extraction_version=extraction.parser_version, resume_version=resume.content_version, reference_date=payload.reference_date, stale=False)
    session.add(result)
    session.flush()
    return result


@router.get("/resumes/{resume_id}/anomalies", response_model=AnomalyList)
def list_resume_anomalies(resume_id: UUID, offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), application_id: UUID | None = None, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    authorized_resume(resume_id, application_id, user, session)
    query = select(AnomalyResult).where(AnomalyResult.resume_id == resume_id).order_by(AnomalyResult.created_at.desc())
    rows = list(session.scalars(query.offset(offset).limit(limit)).all())
    total = session.scalar(select(func.count()).select_from(AnomalyResult).where(AnomalyResult.resume_id == resume_id)) or 0
    return AnomalyList(items=rows, total=total, offset=offset, limit=limit)


@router.get("/anomalies/{analysis_id}", response_model=AnomalyRead)
def get_anomaly(analysis_id: UUID, application_id: UUID | None = None, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    result = session.get(AnomalyResult, analysis_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    authorized_resume(result.resume_id, application_id or result.application_id, user, session)
    return result
