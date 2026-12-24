from __future__ import annotations

from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models import AnomalyResult, Application, JobRecommendation, LearningRoadmap, RankingResult, RankingRun, Report, Resume, ResumeExtraction, SkillGapResult, User
from app.repositories.resumes import ResumeRepository
from app.schemas.resume import ExtractionRead, ResumeList, ResumeRead
from app.services.document_parser import parse_document
from app.services.resume_extraction_service import extract_resume_text
from app.storage.resume_storage import StorageValidationError, delete_stored_file, resolve_storage_path, store_stream

router = APIRouter(prefix="/api/v1/resumes", tags=["resumes"])


def candidate_only(user: User) -> None:
    if user.role != "candidate" or user.candidate_profile is None:
        raise HTTPException(status_code=403, detail="Candidate ownership is required")


def owner_resume(resume_id: UUID, user: User, session: Session) -> Resume:
    candidate_only(user)
    resume = ResumeRepository(session).by_id_for_owner(resume_id, user.candidate_profile.id)
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume


def resume_read(resume: Resume) -> ResumeRead:
    """Serialize a resume without exposing its private storage path.

    Missing local files are expected after an incomplete storage migration. The
    record remains visible to its owner, but the UI can offer a replacement.
    """
    from app.schemas.resume import ResumeRead

    try:
        resolve_storage_path(resume.storage_uri)
        available = True
    except FileNotFoundError:
        available = False
    return ResumeRead.model_validate(resume).model_copy(update={"storage_available": available})


@router.post("/upload", response_model=ResumeRead, status_code=201)
def upload_resume(file: UploadFile = File(...), user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    candidate_only(user)
    try:
        stored = store_stream(file.file, owner_id=user.candidate_profile.id, filename=file.filename or "", content_type=file.content_type)
    except StorageValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    duplicate = ResumeRepository(session).duplicate_for_owner(user.candidate_profile.id, stored.sha256)
    if duplicate:
        delete_stored_file(stored.relative_path)
        raise HTTPException(status_code=409, detail="This resume has already been uploaded")
    resume = Resume(candidate_id=user.candidate_profile.id, storage_uri=stored.relative_path, original_filename=Path(file.filename or "resume").name, content_sha256=stored.sha256, file_size_bytes=stored.size_bytes, mime_type=stored.mime_type, extraction_status="uploaded")
    try:
        session.add(resume)
        session.flush()
    except Exception:
        delete_stored_file(stored.relative_path)
        raise
    return resume_read(resume)


@router.get("", response_model=ResumeList)
def list_resumes(offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    candidate_only(user)
    items, total = ResumeRepository(session).list_for_owner(user.candidate_profile.id, offset, limit)
    return ResumeList(items=[resume_read(item) for item in items], total=total, offset=offset, limit=limit)


@router.get("/{resume_id}", response_model=ResumeRead)
def get_resume(resume_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    return owner_resume(resume_id, user, session)


@router.get("/{resume_id}/download")
def download_resume(resume_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    resume = owner_resume(resume_id, user, session)
    try:
        path = resolve_storage_path(resume.storage_uri)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Stored resume is unavailable") from exc
    return FileResponse(path, media_type=resume.mime_type, filename=resume.original_filename)


@router.put("/{resume_id}/replace", response_model=ResumeRead)
def replace_resume(resume_id: UUID, file: UploadFile = File(...), user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    """Repair an unavailable resume while preserving its application UUID.

    This is intentionally owner-only and checksum-aware. Existing derived
    results are marked stale and are not reused after replacement.
    """
    resume = owner_resume(resume_id, user, session)
    try:
        stored = store_stream(file.file, owner_id=user.candidate_profile.id, filename=file.filename or "", content_type=file.content_type)
    except StorageValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    duplicate = session.scalar(
        select(Resume).where(
            Resume.candidate_id == user.candidate_profile.id,
            Resume.content_sha256 == stored.sha256,
            Resume.id != resume.id,
        )
    )
    if duplicate:
        delete_stored_file(stored.relative_path)
        raise HTTPException(status_code=409, detail="This resume has already been uploaded")
    old_storage_uri = resume.storage_uri
    resume.storage_uri = stored.relative_path
    resume.original_filename = Path(file.filename or "resume").name
    resume.content_sha256 = stored.sha256
    resume.file_size_bytes = stored.size_bytes
    resume.mime_type = stored.mime_type
    resume.extraction_status = "uploaded"
    resume.processing_error = None
    for anomaly in session.scalars(select(AnomalyResult).where(AnomalyResult.resume_id == resume.id, AnomalyResult.stale.is_(False))).all():
        anomaly.stale = True
        anomaly.stale_reason = "Resume file was replaced"
    for recommendation in session.scalars(select(JobRecommendation).where(JobRecommendation.resume_id == resume.id, JobRecommendation.stale.is_(False))).all():
        recommendation.stale = True
        recommendation.stale_reason = "Resume file was replaced"
    for gap in session.scalars(select(SkillGapResult).where(SkillGapResult.resume_id == resume.id, SkillGapResult.stale.is_(False))).all():
        gap.stale = True
        gap.stale_reason = "Resume file was replaced"
    for roadmap in session.scalars(select(LearningRoadmap).join(SkillGapResult, SkillGapResult.id == LearningRoadmap.skill_gap_result_id).where(SkillGapResult.resume_id == resume.id, LearningRoadmap.stale.is_(False))).all():
        roadmap.stale = True
        roadmap.stale_reason = "Resume file was replaced"
    for report in session.scalars(select(Report).where(Report.owner_user_id == user.id, Report.stale.is_(False))).all():
        if str(report.source_ids.get("resume_id")) == str(resume.id):
            report.stale = True
            report.stale_reason = "Resume file was replaced"
    for ranking_run in session.scalars(
        select(RankingRun)
        .join(RankingResult, RankingResult.ranking_run_id == RankingRun.id)
        .join(Application, RankingResult.application_id == Application.id)
        .where(Application.resume_id == resume.id, RankingRun.status != "stale")
        .distinct()
    ).all():
        ranking_run.status = "stale"
    session.flush()
    session.commit()
    delete_stored_file(old_storage_uri)
    return resume_read(resume)


@router.post("/{resume_id}/extract", response_model=ExtractionRead)
def extract_resume(resume_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    resume = owner_resume(resume_id, user, session)
    try:
        parsed = parse_document(resolve_storage_path(resume.storage_uri))
        if parsed.status == "ocr_required":
            resume.extraction_status = "ocr_required"
            session.flush()
            return ExtractionRead(resume_id=resume.id, status=parsed.status, extracted_data={}, extracted_text=None, model_provenance={}, processing_seconds=None, review_required=True, warnings=parsed.warnings)
        extracted = extract_resume_text(parsed.text)
        extraction = session.scalar(select(ResumeExtraction).where(ResumeExtraction.resume_id == resume.id))
        if extraction is None:
            extraction = ResumeExtraction(resume_id=resume.id)
            session.add(extraction)
        extraction.parser_version = "resume_parser_v1"
        extraction.extracted_data = extracted
        extraction.extracted_text = parsed.text
        extraction.model_provenance = extracted["model_provenance"]
        extraction.processing_seconds = extracted["timing"]["total_seconds"]
        extraction.review_required = True
        for anomaly in session.scalars(select(AnomalyResult).where(AnomalyResult.resume_id == resume.id, AnomalyResult.stale.is_(False))).all():
            anomaly.stale = True
            anomaly.stale_reason = "Resume extraction version changed"
        for recommendation in session.scalars(select(JobRecommendation).where(JobRecommendation.resume_id == resume.id, JobRecommendation.stale.is_(False))).all():
            recommendation.stale = True
            recommendation.stale_reason = "Resume extraction version changed"
        for gap in session.scalars(select(SkillGapResult).where(SkillGapResult.resume_id == resume.id, SkillGapResult.stale.is_(False))).all():
            gap.stale = True
            gap.stale_reason = "Resume extraction version changed"
        for roadmap in session.scalars(select(LearningRoadmap).join(SkillGapResult, SkillGapResult.id == LearningRoadmap.skill_gap_result_id).where(SkillGapResult.resume_id == resume.id, LearningRoadmap.stale.is_(False))).all():
            roadmap.stale = True
            roadmap.stale_reason = "Resume extraction version changed"
        for report in session.scalars(select(Report).where(Report.owner_user_id == user.id, Report.stale.is_(False))).all():
            if str(report.source_ids.get("resume_id")) == str(resume.id):
                report.stale = True
                report.stale_reason = "Resume extraction version changed"
        for ranking_run in session.scalars(
            select(RankingRun)
            .join(RankingResult, RankingResult.ranking_run_id == RankingRun.id)
            .join(Application, RankingResult.application_id == Application.id)
            .where(Application.resume_id == resume.id, RankingRun.status != "stale")
            .distinct()
        ).all():
            ranking_run.status = "stale"
        resume.extraction_status = "completed"
        resume.processing_error = None
        session.flush()
        return ExtractionRead(resume_id=resume.id, status="completed", extracted_data=extracted, extracted_text=parsed.text, model_provenance=extracted["model_provenance"], processing_seconds=extracted["timing"]["total_seconds"], review_required=True, warnings=parsed.warnings + extracted.get("warnings", []))
    except Exception as exc:
        resume.extraction_status = "failed"
        resume.processing_error = "Document processing failed; review the upload and retry."
        session.flush()
        raise HTTPException(status_code=422, detail="Resume could not be parsed or extracted") from exc


@router.get("/{resume_id}/extraction", response_model=ExtractionRead)
def get_extraction(resume_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    resume = owner_resume(resume_id, user, session)
    extraction = session.scalar(select(ResumeExtraction).where(ResumeExtraction.resume_id == resume.id))
    if extraction is None:
        raise HTTPException(status_code=404, detail="Extraction not found")
    return ExtractionRead(resume_id=resume.id, status=resume.extraction_status, extracted_data=extraction.extracted_data, extracted_text=extraction.extracted_text, model_provenance=extraction.model_provenance, processing_seconds=extraction.processing_seconds, review_required=extraction.review_required, warnings=extraction.extracted_data.get("warnings", []))


@router.delete("/{resume_id}", status_code=204)
def delete_resume(resume_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    resume = owner_resume(resume_id, user, session)
    storage_uri = resume.storage_uri
    try:
        session.delete(resume)
        session.flush()
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="This resume is linked to application history and cannot be deleted. Withdrawals preserve the record.") from exc
    delete_stored_file(storage_uri)
