from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models import Application, Job, RankingResult, RankingRun, ResumeExtraction, User
from app.schemas.application import RankingCreate, RankingResultRead, RankingRunRead
from app.services.ranking_service import rank_candidates

router = APIRouter(prefix="/api/v1", tags=["rankings"])


def owned_job(job_id: UUID, user: User, session: Session) -> Job:
    if user.role != "employer" or user.employer_profile is None:
        raise HTTPException(status_code=403, detail="Employer ownership is required")
    job = session.scalar(select(Job).where(Job.id == job_id, Job.employer_id == user.employer_profile.id))
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("/jobs/{job_id}/rankings", response_model=RankingRunRead, status_code=201)
def create_ranking(job_id: UUID, payload: RankingCreate, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    job = owned_job(job_id, user, session)
    applications = list(session.scalars(select(Application).where(Application.job_id == job.id, Application.status == "submitted")).all())
    candidates = []
    application_by_candidate = {}
    for application in applications:
        extraction = session.scalar(select(ResumeExtraction).where(ResumeExtraction.resume_id == application.resume_id))
        if extraction is None or not extraction.extracted_text:
            continue
        candidate_id = str(application.candidate_id)
        candidates.append({"candidate_id": candidate_id, "text": extraction.extracted_text})
        application_by_candidate[candidate_id] = application
    if not candidates:
        raise HTTPException(status_code=409, detail="No active applications have extractable shared resumes")
    try:
        result = rank_candidates(job.description, candidates, top_k=payload.top_k)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Ranking could not be completed with the local artifacts") from exc
    status = "review_required" if any(row.get("status") == "evidence_review" for row in result["candidates"]) else "completed"
    run = RankingRun(job_id=job.id, model_version="ranking_v1_neural_pointwise", artifact_provenance=result["model_provenance"], status=status, top_k=payload.top_k)
    session.add(run)
    session.flush()
    for position, row in enumerate(result["candidates"], 1):
        application = application_by_candidate.get(str(row["candidate_id"]))
        session.add(RankingResult(ranking_run_id=run.id, candidate_id=UUID(str(row["candidate_id"])), application_id=application.id if application else None, rank=int(row.get("experimental_rank") or 0), score=row.get("rank_score"), retrieval_rank=row.get("retrieval_rank"), output=row))
    session.flush()
    return run


@router.get("/jobs/{job_id}/rankings", response_model=list[RankingRunRead])
def list_rankings(job_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    job = owned_job(job_id, user, session)
    return list(session.scalars(select(RankingRun).where(RankingRun.job_id == job.id).order_by(RankingRun.created_at.desc())).all())


@router.get("/rankings/{ranking_run_id}", response_model=RankingRunRead)
def get_ranking(ranking_run_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    run = session.get(RankingRun, ranking_run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Ranking run not found")
    owned_job(run.job_id, user, session)
    return run


@router.get("/rankings/{ranking_run_id}/results", response_model=list[RankingResultRead])
def ranking_results(ranking_run_id: UUID, offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=50), user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    run = session.get(RankingRun, ranking_run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Ranking run not found")
    owned_job(run.job_id, user, session)
    return list(session.scalars(select(RankingResult).where(RankingResult.ranking_run_id == run.id).order_by(RankingResult.retrieval_rank).offset(offset).limit(limit)).all())
