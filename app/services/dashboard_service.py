from __future__ import annotations

from collections import Counter
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.session import engine
from app.ml.registry import ModelRegistry
from app.models import (
    AnomalyResult,
    Application,
    AuditLog,
    Job,
    JobRecommendation,
    LearningRoadmap,
    MatchResult,
    RankingResult,
    RankingRun,
    Report,
    Resume,
    ResumeExtraction,
    ResumeSkill,
    Skill,
    SkillGapConfirmation,
    SkillGapResult,
    User,
)


def _date_filter(column, start: datetime | None, end: datetime | None) -> list:
    conditions = []
    if start:
        conditions.append(column >= start)
    if end:
        conditions.append(column <= end)
    return conditions


def _counts(values: list[str], known: tuple[str, ...] = ()) -> dict[str, int]:
    counts = Counter(values)
    return {key: counts.get(key, 0) for key in (*known, *sorted(set(counts) - set(known)))}


def _activity(rows: list, kind: str, id_attribute: str = "id") -> list[dict]:
    return [
        {
            "kind": kind,
            "resource_id": str(getattr(row, id_attribute)),
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


def _date_key(value: datetime) -> str:
    return value.date().isoformat()


def _group_activity(rows: list, attribute: str = "created_at") -> list[dict]:
    counts = Counter(_date_key(getattr(row, attribute)) for row in rows)
    return [{"date": key, "count": counts[key]} for key in sorted(counts)]


def candidate_dashboard(
    session: Session,
    user: User,
    start: datetime | None = None,
    end: datetime | None = None,
) -> dict:
    candidate_id = user.candidate_profile.id
    all_resumes = list(
        session.scalars(
            select(Resume).where(Resume.candidate_id == candidate_id).order_by(Resume.created_at.desc())
        ).all()
    )
    resumes = [row for row in all_resumes if not start or row.created_at >= start]
    resumes = [row for row in resumes if not end or row.created_at <= end]
    resume_ids = [row.id for row in all_resumes]

    skill_rows = (
        list(
            session.execute(
                select(ResumeSkill, Skill)
                .join(Skill, Skill.id == ResumeSkill.skill_id)
                .where(
                    ResumeSkill.resume_id.in_(resume_ids),
                    *_date_filter(ResumeSkill.created_at, start, end),
                )
            ).all()
        )
        if resume_ids
        else []
    )
    category_distribution: Counter[str] = Counter()
    for _, skill in skill_rows:
        category_distribution[(skill.metadata_json or {}).get("category") or "unknown"] += 1

    extractions = (
        list(
            session.scalars(
                select(ResumeExtraction)
                .where(
                    ResumeExtraction.resume_id.in_(resume_ids),
                    *_date_filter(ResumeExtraction.created_at, start, end),
                )
                .order_by(ResumeExtraction.created_at.desc())
            ).all()
        )
        if resume_ids
        else []
    )
    latest_extraction = extractions[0] if extractions else None

    matches = (
        list(
            session.scalars(
                select(MatchResult)
                .where(
                    MatchResult.resume_id.in_(resume_ids),
                    MatchResult.human_review_status != "stale",
                    *_date_filter(MatchResult.created_at, start, end),
                )
                .order_by(MatchResult.created_at.desc())
            ).all()
        )
        if resume_ids
        else []
    )
    recommendations = (
        list(
            session.scalars(
                select(JobRecommendation)
                .join(Job, Job.id == JobRecommendation.job_id)
                .where(
                    JobRecommendation.resume_id.in_(resume_ids),
                    JobRecommendation.stale.is_(False),
                    Job.status == "published",
                    *_date_filter(JobRecommendation.created_at, start, end),
                )
                .order_by(JobRecommendation.created_at.desc())
            ).all()
        )
        if resume_ids
        else []
    )
    applications = list(
        session.scalars(
            select(Application)
            .where(
                Application.candidate_id == candidate_id,
                *_date_filter(Application.created_at, start, end),
            )
            .order_by(Application.created_at.desc())
        ).all()
    )
    gaps = list(
        session.scalars(
            select(SkillGapResult).where(
                SkillGapResult.candidate_id == candidate_id,
                SkillGapResult.stale.is_(False),
                *_date_filter(SkillGapResult.created_at, start, end),
            )
        ).all()
    )
    gap_ids = [row.id for row in gaps]
    confirmations = (
        list(
            session.scalars(
                select(SkillGapConfirmation).where(SkillGapConfirmation.skill_gap_result_id.in_(gap_ids))
            ).all()
        )
        if gap_ids
        else []
    )
    roadmaps = list(
        session.scalars(
            select(LearningRoadmap).where(
                LearningRoadmap.candidate_id == candidate_id,
                LearningRoadmap.stale.is_(False),
                *_date_filter(LearningRoadmap.created_at, start, end),
            )
        ).all()
    )
    anomalies = (
        list(
            session.scalars(
                select(AnomalyResult)
                .where(
                    AnomalyResult.resume_id.in_(resume_ids),
                    AnomalyResult.stale.is_(False),
                    *_date_filter(AnomalyResult.created_at, start, end),
                )
            ).all()
        )
        if resume_ids
        else []
    )

    roadmap_items = [
        item
        for roadmap in roadmaps
        for item in (roadmap.output or {}).get("learning_sequence", [])
        if isinstance(item, dict)
    ]
    recommendation_summaries = []
    for row in sorted(recommendations, key=lambda item: (item.rank is None, item.rank or 0, item.created_at))[:10]:
        output = row.output or {}
        recommendation_summaries.append(
            {
                "job_id": str(row.job_id),
                "rank": row.rank,
                "relevance": output.get("relevance_score", output.get("score")),
                "review_status": row.review_status,
                "model_version": row.model_version,
            }
        )

    activity = (
        _activity(resumes, "resume")
        + _activity(applications, "application")
        + _activity(matches, "match")
        + _activity(recommendations, "recommendation")
        + _activity(gaps, "skill_gap")
        + _activity(roadmaps, "roadmap")
    )
    activity.sort(key=lambda item: item["created_at"], reverse=True)

    return {
        "scope": "candidate",
        "filters": {"start": start.isoformat() if start else None, "end": end.isoformat() if end else None},
        "resume_summary": {
            "count": len(resumes),
            "processing_status": _counts([row.extraction_status for row in resumes], ("pending", "processing", "completed", "failed", "ocr_required")),
            "latest_valid_extraction": {
                "resume_id": str(latest_extraction.resume_id),
                "parser_version": latest_extraction.parser_version,
                "review_required": latest_extraction.review_required,
            }
            if latest_extraction
            else None,
        },
        "skills": {
            "canonical_count": len({str(skill.id) for _, skill in skill_rows}),
            "evidence_count": len(skill_rows),
            "names": sorted({skill.canonical_name for _, skill in skill_rows}),
            "category_distribution": dict(sorted(category_distribution.items())),
            "status_distribution": _counts([link.status for link, _ in skill_rows]),
        },
        "match_scores": {
            "latest_valid": [
                {
                    "id": str(row.id),
                    "score": row.score,
                    "job_id": str(row.job_id) if row.job_id else None,
                    "human_review_status": row.human_review_status,
                    "created_at": row.created_at.isoformat(),
                }
                for row in matches[:20]
            ],
            "history_count": len(matches),
            "available_count": sum(row.score is not None for row in matches),
            "unavailable_count": sum(row.score is None for row in matches),
        },
        "recommendations": {
            "active_count": len(recommendations),
            "history_available": bool(resume_ids),
            "review_status_distribution": _counts([row.review_status for row in recommendations]),
            "summaries": recommendation_summaries,
        },
        "applications": {
            "count": len(applications),
            "status_distribution": _counts([row.status for row in applications], ("submitted", "withdrawn")),
            "recent_activity": _group_activity(applications),
        },
        "skill_gaps": {
            "active_analyses": len(gaps),
            "verification_status_distribution": _counts([row.verification_status for row in gaps]),
            "confirmed_learning_needs": sum(item.decision == "confirm_learning_need" for item in confirmations),
            "confirmation_distribution": _counts([item.decision for item in confirmations]),
        },
        "roadmaps": {
            "active_count": len(roadmaps),
            "total_items": len(roadmap_items),
            "progress": _counts([item.get("progress_status", "not_started") for item in roadmap_items], ("not_started", "in_progress", "completed")),
        },
        "inconsistency_review": {
            "active_analysis_count": len(anomalies),
            "review_required_count": sum(row.review_status == "review_required" for row in anomalies),
            "status_distribution": _counts([row.review_status for row in anomalies]),
        },
        "recent_activity": activity[:20],
        "data_quality": {"stale_results_excluded": True, "unavailable_values_are_null": True, "historical_trends_inferred": False},
    }


def employer_dashboard(
    session: Session,
    user: User,
    start: datetime | None = None,
    end: datetime | None = None,
) -> dict:
    employer_id = user.employer_profile.id
    all_jobs = list(session.scalars(select(Job).where(Job.employer_id == employer_id).order_by(Job.created_at.desc())).all())
    jobs = [row for row in all_jobs if not start or row.created_at >= start]
    jobs = [row for row in jobs if not end or row.created_at <= end]
    job_ids = [job.id for job in jobs]
    applications = (
        list(
            session.scalars(
                select(Application)
                .join(Job, Job.id == Application.job_id)
                .where(Job.employer_id == employer_id, *_date_filter(Application.created_at, start, end))
                .order_by(Application.created_at.desc())
            ).all()
        )
        if job_ids
        else []
    )
    runs = (
        list(
            session.scalars(
                select(RankingRun)
                .where(RankingRun.job_id.in_(job_ids), *_date_filter(RankingRun.created_at, start, end))
                .order_by(RankingRun.created_at.desc())
            ).all()
        )
        if job_ids
        else []
    )
    results = (
        list(
            session.scalars(
                select(RankingResult)
                .join(RankingRun, RankingRun.id == RankingResult.ranking_run_id)
                .where(RankingRun.job_id.in_(job_ids), *_date_filter(RankingResult.created_at, start, end))
            ).all()
        )
        if job_ids
        else []
    )
    matches = (
        list(
            session.scalars(
                select(MatchResult)
                .join(Job, Job.id == MatchResult.job_id)
                .where(
                    Job.employer_id == employer_id,
                    MatchResult.human_review_status != "stale",
                    *_date_filter(MatchResult.created_at, start, end),
                )
            ).all()
        )
        if job_ids
        else []
    )
    reports = list(
        session.scalars(
            select(Report)
            .where(Report.owner_user_id == user.id, *_date_filter(Report.created_at, start, end))
            .order_by(Report.created_at.desc())
        ).all()
    )
    application_by_job = {
        str(job.id): {
            "job_id": str(job.id),
            "title": job.title,
            "count": sum(app.job_id == job.id for app in applications),
            "active": sum(app.job_id == job.id and app.status == "submitted" for app in applications),
            "withdrawn": sum(app.job_id == job.id and app.status == "withdrawn" for app in applications),
        }
        for job in jobs
    }
    result_states = [row.output.get("status", "unknown") for row in results]
    report_activity = _group_activity(reports)
    return {
        "scope": "employer",
        "filters": {"start": start.isoformat() if start else None, "end": end.isoformat() if end else None},
        "jobs": {
            "total": len(jobs),
            "published": sum(job.status == "published" for job in jobs),
            "draft": sum(job.status == "draft" for job in jobs),
            "closed": sum(job.status == "closed" for job in jobs),
            "status_distribution": _counts([job.status for job in jobs], ("draft", "published", "closed")),
            "applications_per_job": application_by_job,
        },
        "applications": {
            "total": len(applications),
            "active": sum(app.status == "submitted" for app in applications),
            "withdrawn": sum(app.status == "withdrawn" for app in applications),
            "status_distribution": _counts([app.status for app in applications], ("submitted", "withdrawn")),
        },
        "ranking": {
            "run_count": len(runs),
            "run_status_distribution": _counts([run.status for run in runs]),
            "experimentally_ranked": result_states.count("experimental_ranked"),
            "evidence_review": result_states.count("evidence_review"),
            "not_reranked": result_states.count("not_reranked"),
            "withdrawn": result_states.count("withdrawn"),
            "result_state_distribution": _counts(result_states),
        },
        "match_scores": {
            "available_count": sum(row.score is not None for row in matches),
            "unavailable_count": sum(row.score is None for row in matches),
            "scores": [row.score for row in matches if row.score is not None],
        },
        "authorized_resume_analysis": {"active_application_count": sum(app.status == "submitted" for app in applications)},
        "report_activity": {
            "count": len(reports),
            "status_distribution": _counts([row.status for row in reports]),
            "format_distribution": _counts([row.report_format for row in reports]),
            "recent_activity": report_activity,
        },
        "activity": _group_activity(applications),
        "data_quality": {"historical_trends_inferred": False, "private_candidate_content_excluded": True},
    }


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

    reports = list(session.scalars(select(Report)).all())
    operational_reports = [row for row in reports if (row.authorization_scope or {}).get("operational_only") is True]
    audit_logs = list(session.scalars(select(AuditLog).order_by(AuditLog.created_at.desc())).all())
    return {
        "scope": "administrator",
        "users": {
            "by_role": _counts([user.role for user in users], ("candidate", "employer", "administrator")),
            "active": sum(user.status == "active" for user in users),
            "disabled": sum(user.status == "disabled" for user in users),
            "status_distribution": _counts([user.status for user in users], ("active", "disabled")),
        },
        "resumes": {
            "total": session.scalar(select(func.count()).select_from(Resume)) or 0,
            "processing_status": {
                status: count
                for status, count in session.execute(
                    select(Resume.extraction_status, func.count()).group_by(Resume.extraction_status)
                ).all()
            },
        },
        "jobs": {"total": session.scalar(select(func.count()).select_from(Job)) or 0},
        "applications": {"total": session.scalar(select(func.count()).select_from(Application)) or 0},
        "reports": {
            "operational_count": len(operational_reports),
            "status_distribution": _counts([row.status for row in operational_reports]),
            "format_distribution": _counts([row.report_format for row in operational_reports]),
        },
        "model_registry": {
            "registered_count": registry.count,
            "available_count": sum(availability.values()),
            "all_available": all(availability.values()),
            "runtime_verified": "historical_offline_verification",
        },
        "database": {"status": database_status},
        "audit": {
            "event_count": len(audit_logs),
            "action_distribution": _counts([row.action for row in audit_logs]),
            "resource_distribution": _counts([row.resource_type for row in audit_logs]),
            "latest_event_at": audit_logs[0].created_at.isoformat() if audit_logs else None,
        },
        "data_quality": {"private_report_content_excluded": True, "infrastructure_telemetry_inferred": False},
    }
