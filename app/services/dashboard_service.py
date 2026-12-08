from __future__ import annotations

from datetime import datetime
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.session import engine
from app.ml.registry import ModelRegistry
from app.models import (AnomalyResult, Application, AuditLog, CandidateProfile, Job, JobRecommendation, JobSkill, LearningRoadmap, MatchResult, RankingResult, RankingRun, Resume, ResumeExtraction, ResumeSkill, Skill, SkillGapConfirmation, SkillGapResult, User)


def _date_filter(column, start: datetime | None, end: datetime | None):
    conditions = []
    if start:
        conditions.append(column >= start)
    if end:
        conditions.append(column <= end)
    return conditions


def candidate_dashboard(session: Session, user: User, start: datetime | None = None, end: datetime | None = None) -> dict:
    candidate_id = user.candidate_profile.id
    resumes = list(session.scalars(select(Resume).where(Resume.candidate_id == candidate_id).order_by(Resume.created_at.desc())).all())
    resume_ids = [row.id for row in resumes]
    skills = list(session.execute(select(ResumeSkill, Skill).join(Skill, Skill.id == ResumeSkill.skill_id).where(ResumeSkill.resume_id.in_(resume_ids))).all()) if resume_ids else []
    category_distribution: dict[str, int] = {}
    for _, skill in skills:
        category = (skill.metadata_json or {}).get("category") or "unknown"
        category_distribution[category] = category_distribution.get(category, 0) + 1
    latest_extraction = session.scalar(select(ResumeExtraction).where(ResumeExtraction.resume_id.in_(resume_ids)).order_by(ResumeExtraction.created_at.desc()).limit(1)) if resume_ids else None
    matches = list(session.scalars(select(MatchResult).where(MatchResult.resume_id.in_(resume_ids), MatchResult.human_review_status != "stale", *(_date_filter(MatchResult.created_at, start, end)))).all()) if resume_ids else []
    recommendations = list(session.scalars(select(JobRecommendation).join(Job, Job.id == JobRecommendation.job_id).where(JobRecommendation.resume_id.in_(resume_ids), JobRecommendation.stale.is_(False), Job.status == "published")).all()) if resume_ids else []
    applications = list(session.scalars(select(Application).where(Application.candidate_id == candidate_id, *(_date_filter(Application.created_at, start, end)))).all())
    gaps = list(session.scalars(select(SkillGapResult).where(SkillGapResult.candidate_id == candidate_id, SkillGapResult.stale.is_(False))).all())
    roadmaps = list(session.scalars(select(LearningRoadmap).where(LearningRoadmap.candidate_id == candidate_id, LearningRoadmap.stale.is_(False))).all())
    anomalies = list(session.scalars(select(AnomalyResult).where(AnomalyResult.resume_id.in_(resume_ids), AnomalyResult.stale.is_(False))).all()) if resume_ids else []
    return {"scope": "candidate", "resume_summary": {"count": len(resumes), "processing_status": {status: sum(row.extraction_status == status for row in resumes) for status in sorted({row.extraction_status for row in resumes})}, "latest_valid_extraction": {"resume_id": str(latest_extraction.resume_id), "parser_version": latest_extraction.parser_version, "review_required": latest_extraction.review_required} if latest_extraction else None}, "skills": {"canonical_count": len({str(skill.id) for _, skill in skills}), "names": sorted({skill.canonical_name for _, skill in skills}), "category_distribution": category_distribution}, "match_scores": {"latest_valid": [{"id": str(row.id), "score": row.score, "job_id": str(row.job_id), "created_at": row.created_at.isoformat()} for row in sorted(matches, key=lambda item: item.created_at, reverse=True)[:20]], "history_count": len(matches)}, "recommendations": {"active_count": len(recommendations), "history_available": bool(resume_ids)}, "applications": {"count": len(applications), "status_distribution": {status: sum(row.status == status for row in applications) for status in sorted({row.status for row in applications})}}, "skill_gaps": {"active_analyses": len(gaps), "confirmed_learning_needs": sum(len([item for item in (row.output.get("confirmations", [])) if item.get("decision") == "confirm_learning_need"]) for row in gaps)}, "roadmaps": {"active_count": len(roadmaps), "progress": {status: sum(1 for roadmap in roadmaps for item in roadmap.output.get("learning_sequence", []) if item.get("progress_status") == status) for status in ("not_started", "in_progress", "completed")}}, "inconsistency_review": {"active_analysis_count": len(anomalies), "review_required_count": sum(row.review_status == "review_required" for row in anomalies)}, "data_quality": {"stale_results_excluded": True, "unavailable_values_are_null": True}}


def employer_dashboard(session: Session, user: User, start: datetime | None = None, end: datetime | None = None) -> dict:
    employer_id = user.employer_profile.id
    jobs = list(session.scalars(select(Job).where(Job.employer_id == employer_id)).all())
    job_ids = [job.id for job in jobs]
    applications = list(session.scalars(select(Application).join(Job, Job.id == Application.job_id).where(Job.employer_id == employer_id, *(_date_filter(Application.created_at, start, end)))).all()) if job_ids else []
    runs = list(session.scalars(select(RankingRun).where(RankingRun.job_id.in_(job_ids))).all()) if job_ids else []
    results = list(session.scalars(select(RankingResult).join(RankingRun, RankingRun.id == RankingResult.ranking_run_id).where(RankingRun.job_id.in_(job_ids))).all()) if job_ids else []
    matches = list(session.scalars(select(MatchResult).join(Job, Job.id == MatchResult.job_id).where(Job.employer_id == employer_id, MatchResult.human_review_status != "stale")).all()) if job_ids else []
    return {"scope": "employer", "jobs": {"total": len(jobs), "published": sum(job.status == "published" for job in jobs), "draft": sum(job.status == "draft" for job in jobs), "closed": sum(job.status == "closed" for job in jobs), "applications_per_job": {str(job.id): sum(app.job_id == job.id for app in applications) for job in jobs}}, "applications": {"active": sum(app.status == "submitted" for app in applications), "withdrawn": sum(app.status == "withdrawn" for app in applications), "status_distribution": {status: sum(app.status == status for app in applications) for status in sorted({app.status for app in applications})}}, "ranking": {"latest_valid_runs": len(runs), "experimentally_ranked": sum(row.output.get("status") == "experimental_ranked" for row in results), "evidence_review": sum(row.output.get("status") == "evidence_review" for row in results), "not_reranked": sum(row.output.get("status") == "not_reranked" for row in results)}, "match_scores": {"available_count": sum(row.score is not None for row in matches), "scores": [row.score for row in matches if row.score is not None]}, "authorized_resume_analysis": {"active_application_count": sum(app.status == "submitted" for app in applications)}, "activity": {"application_events": [{"date": app.created_at.date().isoformat(), "count": 1} for app in applications]}}


def admin_dashboard(session: Session) -> dict:
    users = list(session.scalars(select(User)).all())
    registry = ModelRegistry()
    availability = registry.availability()
    database_status = "ready"
    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")
    except Exception:
        database_status = "unavailable"
    return {"scope": "administrator", "users": {"by_role": {role: sum(user.role == role for user in users) for role in sorted({user.role for user in users})}, "active": sum(user.status == "active" for user in users), "disabled": sum(user.status == "disabled" for user in users)}, "resumes": {"total": session.scalar(select(func.count()).select_from(Resume)) or 0, "processing_status": {status: count for status, count in session.execute(select(Resume.extraction_status, func.count()).group_by(Resume.extraction_status)).all()}}, "jobs": {"total": session.scalar(select(func.count()).select_from(Job)) or 0}, "applications": {"total": session.scalar(select(func.count()).select_from(Application)) or 0}, "model_registry": {"registered_count": registry.count, "available_count": sum(availability.values()), "all_available": all(availability.values())}, "database": {"status": database_status}, "audit": {"event_count": session.scalar(select(func.count()).select_from(AuditLog)) or 0}}
