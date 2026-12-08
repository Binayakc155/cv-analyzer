from __future__ import annotations

import csv
import io
import json
from datetime import datetime
from uuid import UUID

from fastapi import HTTPException
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (AnomalyResult, Application, Job, JobRecommendation, LearningRoadmap, MatchResult, RankingResult, RankingRun, Report, Resume, ResumeExtraction, ResumeSkill, Skill, SkillGapResult, User)
from app.services.dashboard_service import admin_dashboard, candidate_dashboard, employer_dashboard

ALLOWED_TYPES = {"resume_analysis", "extracted_skills", "resume_matching", "resume_inconsistency", "job_recommendation", "skill_gap_analysis", "learning_roadmap", "candidate_ranking", "employer_analytics", "admin_health", "candidate_dashboard", "employer_dashboard"}


def _owned_resume(session: Session, user: User, resume_id: UUID) -> Resume:
    if user.role != "candidate" or not user.candidate_profile:
        raise HTTPException(403, "Candidate ownership is required")
    row = session.scalar(select(Resume).where(Resume.id == resume_id, Resume.candidate_id == user.candidate_profile.id))
    if not row:
        raise HTTPException(404, "Resume not found")
    return row


def _payload(session: Session, user: User, request) -> tuple[dict, dict, dict, dict]:
    if request.report_type not in ALLOWED_TYPES:
        raise HTTPException(422, "Unsupported report type")
    source: dict = {}
    versions: dict = {}
    scope = {"owner_user_id": str(user.id), "role": user.role}
    typ = request.report_type
    if typ == "candidate_dashboard":
        if user.role != "candidate": raise HTTPException(403, "Candidate access required")
        return candidate_dashboard(session, user, request.from_date, request.to_date), source, versions, scope
    if typ == "employer_dashboard" or typ == "employer_analytics":
        if user.role != "employer": raise HTTPException(403, "Employer access required")
        data = employer_dashboard(session, user, request.from_date, request.to_date)
        if user.employer_profile:
            apps = session.scalars(select(Application).join(Job, Job.id == Application.job_id).where(Job.employer_id == user.employer_profile.id, Application.status == "submitted")).all()
            source["job_ids"] = [str(job.id) for job in session.scalars(select(Job).where(Job.employer_id == user.employer_profile.id)).all()]
            source["application_ids"] = [str(app.id) for app in apps]
            scope["application_ids"] = source["application_ids"]
        return data, source, versions, scope
    if typ == "admin_health":
        if user.role != "administrator": raise HTTPException(403, "Administrator access required")
        return admin_dashboard(session), source, versions, {"owner_user_id": str(user.id), "role": "administrator", "operational_only": True}
    if typ == "candidate_ranking":
        if user.role != "employer" or not user.employer_profile or not request.job_id:
            raise HTTPException(403, "Employer-owned job access is required")
        job = session.scalar(select(Job).where(Job.id == request.job_id, Job.employer_id == user.employer_profile.id))
        if not job: raise HTTPException(404, "Job not found")
        runs = session.scalars(select(RankingRun).where(RankingRun.job_id == job.id).order_by(RankingRun.created_at.desc())).all()
        latest = runs[0] if runs else None
        results = session.scalars(select(RankingResult).where(RankingResult.ranking_run_id == latest.id).order_by(RankingResult.rank)) if latest else []
        result_rows = list(results) if latest else []
        apps = [str(row.application_id) for row in result_rows if row.application_id]
        source.update({"job_id": str(job.id), "application_ids": apps}); scope["application_ids"] = apps
        return {"job_id": str(job.id), "ranking_run_id": str(latest.id) if latest else None, "results": [{"rank": row.rank, "score": row.score, "application_id": str(row.application_id) if row.application_id else None, "output": row.output} for row in result_rows], "human_review_required": True, "experimental": True}, source, {"job_version": job.content_version, "model_version": latest.model_version if latest else None}, scope
    if user.role != "candidate":
        raise HTTPException(403, "This report is candidate-private")
    if typ in {"resume_analysis", "extracted_skills", "job_recommendation"}:
        if not request.resume_id: raise HTTPException(422, "resume_id is required")
        resume = _owned_resume(session, user, request.resume_id)
        source["resume_id"] = str(resume.id); versions["resume_version"] = resume.content_version
        extraction = session.scalar(select(ResumeExtraction).where(ResumeExtraction.resume_id == resume.id))
        if typ == "resume_analysis":
            data = extraction.extracted_data if extraction else {}
            return {"resume_id": str(resume.id), "filename": resume.original_filename, "status": resume.extraction_status, "review_status": resume.human_review_status, "extraction": {"fields": data.get("fields", {}), "entity_count": len(data.get("entities", [])) if isinstance(data, dict) else 0, "review_required": extraction.review_required if extraction else True}}, source, versions, scope
        if typ == "extracted_skills":
            rows = session.execute(select(ResumeSkill, Skill).join(Skill, Skill.id == ResumeSkill.skill_id).where(ResumeSkill.resume_id == resume.id)).all()
            return {"resume_id": str(resume.id), "skills": [{"skill_key": skill.skill_key, "canonical_name": skill.canonical_name, "status": link.status} for link, skill in rows], "review_required": True}, source, versions, scope
        rows = session.scalars(select(JobRecommendation).where(JobRecommendation.resume_id == resume.id, JobRecommendation.stale.is_(False))).all()
        return {"resume_id": str(resume.id), "recommendations": [{"job_id": str(row.job_id), "rank": row.rank, "review_status": row.review_status, "output": row.output} for row in rows], "prototype_only": True, "human_review_required": True}, source, versions, scope
    if typ == "resume_matching":
        if not request.analysis_id: raise HTTPException(422, "analysis_id is required")
        row = session.get(MatchResult, request.analysis_id)
        if not row or not row.resume_id: raise HTTPException(404, "Match analysis not found")
        _owned_resume(session, user, row.resume_id)
        source.update({"analysis_id": str(row.id), "resume_id": str(row.resume_id), "job_id": str(row.job_id)})
        return {"analysis_id": str(row.id), "score": row.score, "output": row.output, "human_review_status": row.human_review_status, "not_a_hiring_probability": True}, source, {"resume_version": row.resume_version, "job_version": row.job_version, "model_version": row.model_version}, scope
    if typ == "resume_inconsistency":
        if not request.analysis_id: raise HTTPException(422, "analysis_id is required")
        row = session.get(AnomalyResult, request.analysis_id)
        if not row: raise HTTPException(404, "Inconsistency analysis not found")
        _owned_resume(session, user, row.resume_id); source.update({"analysis_id": str(row.id), "resume_id": str(row.resume_id)})
        return {"analysis_id": str(row.id), "flags": row.flags, "review_status": row.review_status, "interpretation": "Flags require human verification and are not proof of fraud."}, source, {"resume_version": row.resume_version, "model_version": row.model_version}, scope
    if typ == "skill_gap_analysis":
        if not request.analysis_id: raise HTTPException(422, "analysis_id is required")
        row = session.get(SkillGapResult, request.analysis_id)
        if not row or not row.resume_id: raise HTTPException(404, "Skill-gap analysis not found")
        _owned_resume(session, user, row.resume_id); source.update({"analysis_id": str(row.id), "resume_id": str(row.resume_id), "job_id": str(row.job_id)})
        return {"analysis_id": str(row.id), "output": row.output, "verification_status": row.verification_status, "prototype_only": True, "verification_required": True}, source, {"resume_version": row.resume_version, "job_version": row.job_version, "model_version": row.model_version}, scope
    if typ == "learning_roadmap":
        if not request.roadmap_id: raise HTTPException(422, "roadmap_id is required")
        row = session.get(LearningRoadmap, request.roadmap_id)
        if not row or user.candidate_profile is None or row.candidate_id != user.candidate_profile.id: raise HTTPException(404, "Roadmap not found")
        source.update({"roadmap_id": str(row.id), "job_id": str(row.job_id) if row.job_id else None})
        return {"roadmap_id": str(row.id), "output": row.output, "review_status": row.review_status, "prototype_only": True}, source, {"resume_version": row.resume_version, "job_version": row.job_version, "knowledge_graph_version": row.knowledge_graph_version}, scope
    raise HTTPException(403, "This report is not available for the current role")


def serialize_payload(payload: dict, fmt: str, title: str) -> tuple[bytes, str, str]:
    if fmt == "json": return json.dumps(payload, ensure_ascii=False, indent=2, default=str).encode("utf-8"), "application/json", "json"
    if fmt == "csv":
        output = io.StringIO(); writer = csv.writer(output); writer.writerow(["field", "value"])
        for key, value in payload.items():
            text = json.dumps(value, ensure_ascii=False, default=str) if isinstance(value, (dict, list)) else str(value)
            if text and text[0] in "=+-@": text = "'" + text
            writer.writerow([key, text])
        return output.getvalue().encode("utf-8-sig"), "text/csv", "csv"
    buffer = io.BytesIO(); doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=.6*inch, leftMargin=.6*inch)
    styles = getSampleStyleSheet(); story = [Paragraph(title, styles["Title"]), Spacer(1, 10), Paragraph("Human review required. Prototype outputs are not hiring decisions, fraud proof, or verified probabilities.", styles["Normal"]), Spacer(1, 10)]
    rows = [[Paragraph("Field", styles["Heading4"]), Paragraph("Value", styles["Heading4"])]]
    for key, value in payload.items(): rows.append([str(key), Paragraph(str(json.dumps(value, ensure_ascii=False, default=str)), styles["BodyText"])])
    table = Table(rows, colWidths=[1.7*inch, 5.8*inch], repeatRows=1); table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#dbeafe")), ("GRID", (0,0), (-1,-1), .25, colors.grey), ("VALIGN", (0,0), (-1,-1), "TOP")]))
    story.append(table)
    doc.build(story, onFirstPage=_page_number, onLaterPages=_page_number)
    return buffer.getvalue(), "application/pdf", "pdf"


def _page_number(canvas, doc):
    canvas.saveState(); canvas.setFont("Helvetica", 8); canvas.drawRightString(7.7*inch, .35*inch, f"Page {doc.page}"); canvas.restoreState()
