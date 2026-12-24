from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import case, select
from sqlalchemy.orm import Session, selectinload

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models import Application, Job, JobSkill, RankingResult, RankingRun, Resume, ResumeExtraction, ResumeSkill, User
from app.schemas.application import RankingCreate, RankingResultRead, RankingRunRead
from app.services.ranking_service import rank_candidates
from app.services.screening_support import application_details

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
    applications = list(session.scalars(select(Application).where(Application.job_id == job.id, Application.status == "submitted").options(
        selectinload(Application.candidate),
        selectinload(Application.resume).selectinload(Resume.extraction),
        selectinload(Application.resume).selectinload(Resume.skills).selectinload(ResumeSkill.skill),
    )).all())
    candidates = []
    application_by_candidate = {}
    for application in applications:
        extraction = application.resume.extraction if application.resume is not None else None
        if extraction is None or not extraction.extracted_text:
            continue
        candidate_id = str(application.candidate_id)
        candidates.append({"candidate_id": candidate_id, "text": extraction.extracted_text})
        application_by_candidate[candidate_id] = application
    if not candidates:
        raise HTTPException(status_code=409, detail="No active applications have extractable shared resumes")
    try:
        job_skills = list(session.scalars(select(JobSkill).where(JobSkill.job_id == job.id)).all())
        confirmed_requirements = None
        if job_skills and all(row.verification_status == "confirmed" for row in job_skills):
            confirmed_requirements = [
                {"skill_id": row.skill.skill_key, "category": row.requirement_type, "evidence": [{"term": row.skill.canonical_name}]}
                for row in job_skills if row.skill is not None and row.requirement_type in {"mandatory", "preferred"}
            ]
        result = rank_candidates(job.description, candidates, top_k=payload.top_k, confirmed_requirements=confirmed_requirements)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Ranking could not be completed with the local artifacts") from exc
    status = "review_required" if any(row.get("status") == "evidence_review" for row in result["candidates"]) else "completed"
    run = RankingRun(job_id=job.id, model_version="ranking_v1_neural_pointwise", artifact_provenance=result["model_provenance"], status=status, top_k=payload.top_k)
    session.add(run)
    session.flush()
    for position, row in enumerate(result["candidates"], 1):
        application = application_by_candidate.get(str(row["candidate_id"]))
        output = dict(row)
        if application is not None:
            details = application_details(application)
            output["candidate_details"] = details
            requirement_names = {}
            for item in result.get("requirements", []):
                if not isinstance(item, dict) or not item.get("skill_id"):
                    continue
                evidence = item.get("evidence") if isinstance(item.get("evidence"), list) else []
                first = evidence[0] if evidence and isinstance(evidence[0], dict) else {}
                requirement_names[str(item["skill_id"])] = str(first.get("term") or item["skill_id"])
            known = set(details.get("skill_ids", []))
            explanation = row.get("explanation") if isinstance(row.get("explanation"), dict) else {}
            match_score = explanation.get("score")
            output["match_score"] = (float(match_score) / 100.0) if isinstance(match_score, (int, float)) else None
            output["ranking_score"] = row.get("rank_score")
            matched_ids = {str(value) for value in explanation.get("matched_ids", []) if value}
            output["matched_skills"] = [name for key, name in requirement_names.items() if key in (matched_ids or known)]
            output["missing_skills"] = [name for key, name in requirement_names.items() if key not in (matched_ids or known)]
            output["skill_coverage"] = (len(output["matched_skills"]) / len(requirement_names)) if requirement_names else None
            output["score_state"] = row.get("score_state", "review_required")
            output["review_required"] = bool(row.get("review_required", True))
            review_reasons = []
            if explanation.get("unresolved_jd"):
                review_reasons.append("Job requirements need verification")
            if explanation.get("mixed_resume"):
                review_reasons.append("Resume claims need verification")
            output["review_reasons"] = list(dict.fromkeys([*review_reasons, *(row.get("review_reasons") or [])]))
            if row.get("status") == "evidence_review":
                output["score_state"] = "review_required"
                output["review_reasons"] = output["review_reasons"] or ["Model evidence review is required"]
        # `score` is the validated weighted match score consumed by the
        # dashboard/report. The learned ranking score remains separate in the
        # output and determines ordering/rank, per the model contract.
        match_score = output.get("match_score")
        session.add(RankingResult(ranking_run_id=run.id, candidate_id=UUID(str(row["candidate_id"])), application_id=application.id if application else None, rank=int(row.get("experimental_rank") or 0), score=match_score, retrieval_rank=row.get("retrieval_rank"), output=output))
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
    order_bucket = case((RankingResult.rank > 0, 0), else_=1)
    rows = list(session.scalars(select(RankingResult).where(RankingResult.ranking_run_id == run.id).order_by(order_bucket, RankingResult.rank.asc(), RankingResult.retrieval_rank.asc()).offset(offset).limit(limit)).all())
    application_ids = [row.application_id for row in rows if row.application_id]
    applications = {}
    if application_ids:
        applications = {
            str(application.id): application
            for application in session.scalars(select(Application).where(Application.id.in_(application_ids)).options(
                selectinload(Application.candidate),
                selectinload(Application.resume).selectinload(Resume.extraction),
                selectinload(Application.resume).selectinload(Resume.skills).selectinload(ResumeSkill.skill),
            )).all()
        }
    response = []
    for row in rows:
        output = dict(row.output or {})
        if row.application_id:
            application = applications.get(str(row.application_id))
            if application is not None:
                output["candidate_details"] = application_details(application)
        response.append({"id": row.id, "ranking_run_id": row.ranking_run_id, "candidate_id": row.candidate_id, "application_id": row.application_id, "rank": row.rank, "score": row.score, "retrieval_rank": row.retrieval_rank, "output": output})
    return response
