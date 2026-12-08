from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models import Job, LearningRoadmap, Resume, ResumeExtraction, SkillGapConfirmation, SkillGapResult, User
from app.schemas.skill_gap import RoadmapProgressRequest, RoadmapRead, SkillGapAnalyzeRequest, SkillGapConfirmationRequest, SkillGapList, SkillGapRead
from app.services.skill_gap_service import analyze_skill_gap, generate_roadmap

router = APIRouter(prefix="/api/v1", tags=["skill-gaps"])


def owned_candidate_resume(resume_id: UUID, user: User, session: Session) -> Resume:
    if user.role != "candidate" or user.candidate_profile is None:
        raise HTTPException(status_code=403, detail="Candidate ownership is required")
    resume = session.scalar(select(Resume).where(Resume.id == resume_id, Resume.candidate_id == user.candidate_profile.id))
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume


def owned_gap(analysis_id: UUID, user: User, session: Session) -> SkillGapResult:
    if user.role != "candidate" or user.candidate_profile is None:
        raise HTTPException(status_code=403, detail="Candidate ownership is required")
    result = session.scalar(select(SkillGapResult).where(SkillGapResult.id == analysis_id, SkillGapResult.candidate_id == user.candidate_profile.id))
    if result is None:
        raise HTTPException(status_code=404, detail="Skill-gap analysis not found")
    return result


@router.post("/skill-gaps/analyze", response_model=SkillGapRead, status_code=201)
def analyze_gap(payload: SkillGapAnalyzeRequest, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    resume = owned_candidate_resume(payload.resume_id, user, session)
    job = session.scalar(select(Job).where(Job.id == payload.job_id, Job.status == "published"))
    extraction = session.scalar(select(ResumeExtraction).where(ResumeExtraction.resume_id == resume.id))
    if job is None:
        raise HTTPException(status_code=404, detail="Published job not found")
    if extraction is None or not extraction.extracted_text:
        raise HTTPException(status_code=409, detail="Resume must be extracted before skill-gap analysis")
    try:
        prediction = analyze_skill_gap(extraction.extracted_text, job.description)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Skill-gap analysis could not be completed with local artifacts") from exc
    result = SkillGapResult(candidate_id=user.candidate_profile.id, resume_id=resume.id, job_id=job.id, model_version=prediction["model_version"], output={"model_prediction": prediction, "confirmations": []}, verification_status="review_required", resume_version=resume.content_version, job_version=job.content_version, stale=False)
    session.add(result)
    session.flush()
    return result


@router.get("/skill-gaps", response_model=SkillGapList)
def list_gaps(offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    if user.role != "candidate" or user.candidate_profile is None:
        raise HTTPException(status_code=403, detail="Candidate ownership is required")
    query = select(SkillGapResult).where(SkillGapResult.candidate_id == user.candidate_profile.id).order_by(SkillGapResult.created_at.desc())
    rows = list(session.scalars(query.offset(offset).limit(limit)).all())
    total = session.scalar(select(func.count()).select_from(SkillGapResult).where(SkillGapResult.candidate_id == user.candidate_profile.id)) or 0
    return SkillGapList(items=rows, total=total, offset=offset, limit=limit)


@router.get("/skill-gaps/{analysis_id}", response_model=SkillGapRead)
def get_gap(analysis_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    return owned_gap(analysis_id, user, session)


@router.patch("/skill-gaps/{analysis_id}/confirmations", response_model=SkillGapRead)
def confirm_gap(analysis_id: UUID, payload: SkillGapConfirmationRequest, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    result = owned_gap(analysis_id, user, session)
    prediction_rows = {row["skill_id"]: row for row in result.output.get("model_prediction", {}).get("skills", [])}
    for item in payload.confirmations:
        predicted = prediction_rows.get(item.skill_key)
        if predicted is None:
            raise HTTPException(status_code=400, detail=f"Skill is not present in this analysis: {item.skill_key}")
        existing = session.scalar(select(SkillGapConfirmation).where(SkillGapConfirmation.skill_gap_result_id == result.id, SkillGapConfirmation.skill_key == item.skill_key))
        if existing is None:
            existing = SkillGapConfirmation(skill_gap_result_id=result.id, skill_key=item.skill_key, canonical_name=predicted.get("canonical_name"), decision=item.decision, note=item.note)
            session.add(existing)
        else:
            existing.decision = item.decision
            existing.note = item.note
    session.flush()
    confirmations = list(session.scalars(select(SkillGapConfirmation).where(SkillGapConfirmation.skill_gap_result_id == result.id)).all())
    result.output = {**result.output, "confirmations": [{"skill_key": row.skill_key, "canonical_name": row.canonical_name, "decision": row.decision, "note": row.note} for row in confirmations]}
    session.flush()
    return result


@router.post("/skill-gaps/{analysis_id}/roadmap", response_model=RoadmapRead, status_code=201)
def create_roadmap(analysis_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    result = owned_gap(analysis_id, user, session)
    if result.stale:
        raise HTTPException(status_code=409, detail="Stale analysis must be regenerated before creating a roadmap")
    confirmations = list(session.scalars(select(SkillGapConfirmation).where(SkillGapConfirmation.skill_gap_result_id == result.id)).all())
    try:
        roadmap = generate_roadmap(result.output.get("model_prediction", {}), [{"skill_key": row.skill_key, "canonical_name": row.canonical_name, "decision": row.decision} for row in confirmations])
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Learning roadmap could not be generated") from exc
    row = LearningRoadmap(candidate_id=result.candidate_id, job_id=result.job_id, skill_gap_result_id=result.id, knowledge_graph_version=roadmap["knowledge_graph_version"], output=roadmap, review_status="review_required", resume_version=result.resume_version, job_version=result.job_version, stale=False)
    session.add(row)
    session.flush()
    return row


@router.get("/learning-roadmaps", response_model=list[RoadmapRead])
def list_roadmaps(offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    if user.role != "candidate" or user.candidate_profile is None:
        raise HTTPException(status_code=403, detail="Candidate ownership is required")
    return list(session.scalars(select(LearningRoadmap).where(LearningRoadmap.candidate_id == user.candidate_profile.id).order_by(LearningRoadmap.created_at.desc()).offset(offset).limit(limit)).all())


@router.get("/learning-roadmaps/{roadmap_id}", response_model=RoadmapRead)
def get_roadmap(roadmap_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    if user.role != "candidate" or user.candidate_profile is None:
        raise HTTPException(status_code=403, detail="Candidate ownership is required")
    row = session.scalar(select(LearningRoadmap).where(LearningRoadmap.id == roadmap_id, LearningRoadmap.candidate_id == user.candidate_profile.id))
    if row is None:
        raise HTTPException(status_code=404, detail="Learning roadmap not found")
    return row


@router.patch("/learning-roadmaps/{roadmap_id}/items/{item_id}", response_model=RoadmapRead)
def update_roadmap_item(roadmap_id: UUID, item_id: str, payload: RoadmapProgressRequest, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    row = get_roadmap(roadmap_id, user, session)
    output = dict(row.output)
    items = list(output.get("learning_sequence", []))
    item = next((item for item in items if item.get("item_id") == item_id), None)
    if item is None:
        raise HTTPException(status_code=404, detail="Roadmap item not found")
    item["progress_status"] = payload.status
    item["candidate_reported"] = True
    row.output = {**output, "learning_sequence": items}
    session.flush()
    return row
