from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models import Job, MatchResult, Resume, ResumeExtraction, User
from app.models import Application
from app.schemas.application import ScoreRead
from app.schemas.skill import MatchRead, MatchingRequest
from app.services.matching_service import analyze_match
from app.services.scoring_service import score_match

router = APIRouter(prefix="/api/v1/matching", tags=["matching"])


def candidate_inputs(payload: MatchingRequest, user: User, session: Session) -> tuple[Resume, Job, str]:
    if user.role != "candidate" or user.candidate_profile is None:
        raise HTTPException(status_code=403, detail="Matching is available to candidates only unless an explicit sharing workflow exists")
    resume = session.scalar(select(Resume).where(Resume.id == payload.resume_id, Resume.candidate_id == user.candidate_profile.id))
    job = session.scalar(select(Job).where(Job.id == payload.job_id, Job.status == "published"))
    if resume is None or job is None:
        raise HTTPException(status_code=404, detail="Accessible resume or job not found")
    extraction = session.scalar(select(ResumeExtraction).where(ResumeExtraction.resume_id == resume.id))
    if extraction is None or not extraction.extracted_text:
        raise HTTPException(status_code=409, detail="Resume must be extracted before matching")
    return resume, job, extraction.extracted_text


@router.post("/analyze", response_model=MatchRead, status_code=201)
def analyze(payload: MatchingRequest, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    resume, job, resume_text = candidate_inputs(payload, user, session)
    result = analyze_match(resume_text, job.description, mode=payload.mode)
    row = MatchResult(resume_id=resume.id, job_id=job.id, resume_version=resume.content_version, job_version=job.content_version, model_version="matching_phase12f_v1", artifact_provenance=result["model_versions"], output=result, score=None, human_review_status="pending")
    session.add(row)
    session.flush()
    return MatchRead(id=row.id, resume_id=row.resume_id, job_id=row.job_id, model_version=row.model_version, output=row.output, human_review_status=row.human_review_status, score=row.score, created_at=row.created_at)


@router.get("", response_model=list[MatchRead])
def list_matches(offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    if user.role != "candidate" or user.candidate_profile is None:
        raise HTTPException(status_code=403, detail="Matching is available to candidates only")
    rows = list(session.scalars(select(MatchResult).join(Resume, Resume.id == MatchResult.resume_id).where(Resume.candidate_id == user.candidate_profile.id).order_by(MatchResult.created_at.desc()).offset(offset).limit(limit)).all())
    return [MatchRead(id=row.id, resume_id=row.resume_id, job_id=row.job_id, model_version=row.model_version, output=row.output, human_review_status=row.human_review_status, score=row.score, created_at=row.created_at) for row in rows]


@router.get("/{match_id}", response_model=MatchRead)
def get_match(match_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    if user.role != "candidate" or user.candidate_profile is None:
        raise HTTPException(status_code=403, detail="Matching is available to candidates only")
    row = session.scalar(select(MatchResult).join(Resume, Resume.id == MatchResult.resume_id).where(MatchResult.id == match_id, Resume.candidate_id == user.candidate_profile.id))
    if row is None:
        raise HTTPException(status_code=404, detail="Match not found")
    stale = row.resume_version != session.get(Resume, row.resume_id).content_version or row.job_version != session.get(Job, row.job_id).content_version
    if stale:
        row.human_review_status = "stale"
    return MatchRead(id=row.id, resume_id=row.resume_id, job_id=row.job_id, model_version=row.model_version, output=row.output, human_review_status=row.human_review_status, score=row.score, created_at=row.created_at)


def authorized_match(match_id: UUID, user: User, session: Session) -> MatchResult:
    row = session.get(MatchResult, match_id)
    if row is None or row.resume_id is None or row.job_id is None:
        raise HTTPException(status_code=404, detail="Match not found")
    if user.role == "candidate" and user.candidate_profile is not None:
        resume = session.scalar(select(Resume).where(Resume.id == row.resume_id, Resume.candidate_id == user.candidate_profile.id))
        if resume is None:
            raise HTTPException(status_code=404, detail="Match not found")
        return row
    if user.role == "employer" and user.employer_profile is not None:
        application = session.scalar(select(Application).where(Application.resume_id == row.resume_id, Application.job_id == row.job_id, Application.status == "submitted"))
        job = session.scalar(select(Job).where(Job.id == row.job_id, Job.employer_id == user.employer_profile.id))
        if application is None or job is None:
            raise HTTPException(status_code=404, detail="Match not found")
        return row
    raise HTTPException(status_code=403, detail="Match access is not authorized")


@router.post("/{match_id}/score", response_model=ScoreRead)
def score(match_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    row = authorized_match(match_id, user, session)
    if row.resume_version is not None and row.job_version is not None:
        resume = session.get(Resume, row.resume_id)
        job = session.get(Job, row.job_id)
        if resume.content_version != row.resume_version or job.content_version != row.job_version:
            row.human_review_status = "stale"
            session.flush()
            raise HTTPException(status_code=409, detail="Match is stale and must be recomputed")
    output = row.output
    contextual = output.get("contextual_bert", {})
    probabilities = contextual.get("probabilities", [])
    context = float(probabilities[2] + 0.5 * probabilities[1]) if len(probabilities) >= 3 else None
    requirements = output.get("requirements", [])
    result = score_match(output.get("resume_skills", {}).get("skills", []), requirements, cosine=output.get("semantic_similarity"), context=context, unresolved_jd=sum(r.get("review_required", False) for r in requirements))
    row.score = result["score"]
    row.output = {**output, "weighted_score": result}
    row.human_review_status = "pending"
    session.flush()
    return ScoreRead(match_id=row.id, score=row.score, output=result, human_review_status=row.human_review_status)


@router.get("/{match_id}/score", response_model=ScoreRead)
def get_score(match_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    row = authorized_match(match_id, user, session)
    result = row.output.get("weighted_score")
    if result is None:
        raise HTTPException(status_code=404, detail="Score not generated")
    return ScoreRead(match_id=row.id, score=row.score, output=result, human_review_status=row.human_review_status)
