from __future__ import annotations

import csv
import io
import json
import os
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from uuid import UUID
from xml.sax.saxutils import escape

from fastapi import HTTPException
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    AnomalyResult,
    Application,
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
    SkillGapResult,
    User,
)
from app.services.screening_support import application_details
from app.services.dashboard_service import admin_dashboard, candidate_dashboard, employer_dashboard

ALLOWED_TYPES = {
    "resume_analysis",
    "extracted_skills",
    "resume_matching",
    "resume_inconsistency",
    "job_recommendation",
    "skill_gap_analysis",
    "learning_roadmap",
    "candidate_ranking",
    "employer_analytics",
    "admin_health",
    "candidate_dashboard",
    "employer_dashboard",
}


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
        if user.role != "candidate":
            raise HTTPException(403, "Candidate access required")
        return candidate_dashboard(session, user, request.from_date, request.to_date), source, versions, scope
    if typ in {"employer_dashboard", "employer_analytics"}:
        if user.role != "employer":
            raise HTTPException(403, "Employer access required")
        data = employer_dashboard(session, user, request.from_date, request.to_date)
        if user.employer_profile:
            apps = session.scalars(
                select(Application)
                .join(Job, Job.id == Application.job_id)
                .where(Job.employer_id == user.employer_profile.id, Application.status == "submitted")
            ).all()
            source["job_ids"] = [
                str(job.id) for job in session.scalars(select(Job).where(Job.employer_id == user.employer_profile.id)).all()
            ]
            source["application_ids"] = [str(app.id) for app in apps]
            scope["application_ids"] = source["application_ids"]
        return data, source, versions, scope
    if typ == "admin_health":
        if user.role != "administrator":
            raise HTTPException(403, "Administrator access required")
        return admin_dashboard(session), source, versions, {"owner_user_id": str(user.id), "role": "administrator", "operational_only": True}
    if typ == "candidate_ranking":
        if user.role != "employer" or not user.employer_profile or not request.job_id:
            raise HTTPException(403, "Employer-owned job access is required")
        job = session.scalar(select(Job).where(Job.id == request.job_id, Job.employer_id == user.employer_profile.id))
        if not job:
            raise HTTPException(404, "Job not found")
        runs = session.scalars(select(RankingRun).where(RankingRun.job_id == job.id).order_by(RankingRun.created_at.desc())).all()
        latest = runs[0] if runs else None
        results = session.scalars(select(RankingResult).where(RankingResult.ranking_run_id == latest.id).order_by(RankingResult.rank)) if latest else []
        result_rows = list(results) if latest else []
        result_rows.sort(key=lambda row: (0 if row.rank > 0 else 1, row.rank if row.rank > 0 else 0, row.retrieval_rank or 10**9))
        application_ids = [row.application_id for row in result_rows if row.application_id]
        applications = {
            str(application.id): application
            for application in session.scalars(select(Application).where(Application.id.in_(application_ids)).options(
                selectinload(Application.candidate),
                selectinload(Application.resume).selectinload(Resume.extraction),
                selectinload(Application.resume).selectinload(Resume.skills).selectinload(ResumeSkill.skill),
            )).all()
        } if application_ids else {}
        apps = [str(row.application_id) for row in result_rows if row.application_id]
        source.update({"job_id": str(job.id), "application_ids": apps})
        scope["application_ids"] = apps
        return {
            "job_id": str(job.id),
            "ranking_run_id": str(latest.id) if latest else None,
            "results": [{"rank": row.rank, "score": row.score, "application_id": str(row.application_id) if row.application_id else None, "output": {**(row.output or {}), **({"candidate_details": application_details(applications[str(row.application_id)])} if row.application_id and str(row.application_id) in applications else {})}} for row in result_rows],
            "human_review_required": True,
            "experimental": True,
        }, source, {"job_version": job.content_version, "model_version": latest.model_version if latest else None}, scope
    if typ == "resume_inconsistency" and user.role == "employer":
        if not request.analysis_id:
            raise HTTPException(422, "analysis_id is required")
        row = session.get(AnomalyResult, request.analysis_id)
        if not row or not row.application_id:
            raise HTTPException(404, "Authorized integrity analysis not found")
        application = session.scalar(select(Application).join(Job, Job.id == Application.job_id).where(Application.id == row.application_id, Application.status == "submitted", Job.employer_id == user.employer_profile.id if user.employer_profile else None))
        if not application:
            raise HTTPException(404, "Authorized integrity analysis not found")
        source.update({"analysis_id": str(row.id), "application_id": str(application.id), "resume_id": str(row.resume_id), "job_id": str(application.job_id)})
        scope["application_ids"] = [str(application.id)]
        return {"analysis_id": str(row.id), "flags": row.flags, "review_status": row.review_status, "interpretation": "Flags require human verification and are not proof of fraud."}, source, {"resume_version": row.resume_version, "model_version": row.model_version}, scope
    if user.role != "candidate":
        raise HTTPException(403, "This report is candidate-private")
    if typ in {"resume_analysis", "extracted_skills", "job_recommendation"}:
        if not request.resume_id:
            raise HTTPException(422, "resume_id is required")
        resume = _owned_resume(session, user, request.resume_id)
        source["resume_id"] = str(resume.id)
        versions["resume_version"] = resume.content_version
        extraction = session.scalar(select(ResumeExtraction).where(ResumeExtraction.resume_id == resume.id))
        if typ == "resume_analysis":
            data = extraction.extracted_data if extraction else {}
            return {
                "resume_id": str(resume.id),
                "filename": resume.original_filename,
                "status": resume.extraction_status,
                "review_status": resume.human_review_status,
                "extraction": {"fields": data.get("fields", {}), "entity_count": len(data.get("entities", [])) if isinstance(data, dict) else 0, "review_required": extraction.review_required if extraction else True},
            }, source, versions, scope
        if typ == "extracted_skills":
            rows = session.execute(select(ResumeSkill, Skill).join(Skill, Skill.id == ResumeSkill.skill_id).where(ResumeSkill.resume_id == resume.id)).all()
            return {"resume_id": str(resume.id), "skills": [{"skill_key": skill.skill_key, "canonical_name": skill.canonical_name, "status": link.status} for link, skill in rows], "review_required": True}, source, versions, scope
        rows = session.scalars(select(JobRecommendation).where(JobRecommendation.resume_id == resume.id, JobRecommendation.stale.is_(False))).all()
        return {"resume_id": str(resume.id), "recommendations": [{"job_id": str(row.job_id), "rank": row.rank, "review_status": row.review_status, "output": row.output} for row in rows], "prototype_only": True, "human_review_required": True}, source, versions, scope
    if typ == "resume_matching":
        if not request.analysis_id:
            raise HTTPException(422, "analysis_id is required")
        row = session.get(MatchResult, request.analysis_id)
        if not row or not row.resume_id:
            raise HTTPException(404, "Match analysis not found")
        _owned_resume(session, user, row.resume_id)
        source.update({"analysis_id": str(row.id), "resume_id": str(row.resume_id), "job_id": str(row.job_id)})
        return {"analysis_id": str(row.id), "score": row.score, "output": row.output, "human_review_status": row.human_review_status, "not_a_hiring_probability": True}, source, {"resume_version": row.resume_version, "job_version": row.job_version, "model_version": row.model_version}, scope
    if typ == "resume_inconsistency":
        if not request.analysis_id:
            raise HTTPException(422, "analysis_id is required")
        row = session.get(AnomalyResult, request.analysis_id)
        if not row:
            raise HTTPException(404, "Inconsistency analysis not found")
        _owned_resume(session, user, row.resume_id)
        source.update({"analysis_id": str(row.id), "resume_id": str(row.resume_id)})
        return {"analysis_id": str(row.id), "flags": row.flags, "review_status": row.review_status, "interpretation": "Flags require human verification and are not proof of fraud."}, source, {"resume_version": row.resume_version, "model_version": row.model_version}, scope
    if typ == "skill_gap_analysis":
        if not request.analysis_id:
            raise HTTPException(422, "analysis_id is required")
        row = session.get(SkillGapResult, request.analysis_id)
        if not row or not row.resume_id:
            raise HTTPException(404, "Skill-gap analysis not found")
        _owned_resume(session, user, row.resume_id)
        source.update({"analysis_id": str(row.id), "resume_id": str(row.resume_id), "job_id": str(row.job_id)})
        return {"analysis_id": str(row.id), "output": row.output, "verification_status": row.verification_status, "prototype_only": True, "verification_required": True}, source, {"resume_version": row.resume_version, "job_version": row.job_version, "model_version": row.model_version}, scope
    if typ == "learning_roadmap":
        if not request.roadmap_id:
            raise HTTPException(422, "roadmap_id is required")
        row = session.get(LearningRoadmap, request.roadmap_id)
        if not row or user.candidate_profile is None or row.candidate_id != user.candidate_profile.id:
            raise HTTPException(404, "Roadmap not found")
        source.update({"roadmap_id": str(row.id), "job_id": str(row.job_id) if row.job_id else None})
        return {"roadmap_id": str(row.id), "output": row.output, "review_status": row.review_status, "prototype_only": True}, source, {"resume_version": row.resume_version, "job_version": row.job_version, "knowledge_graph_version": row.knowledge_graph_version}, scope
    raise HTTPException(403, "This report is not available for the current role")


def _document_metadata(report_type: str, source: dict, versions: dict, user: User) -> dict:
    return {
        "brand": "CV Analyzer",
        "report_type": report_type,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "authorized_subject": f"{user.role} account",
        "source_ids": source,
        "source_versions": versions,
        "human_review_required": True,
        "limitations": [
            "This is an authorized snapshot of persisted research-system evidence.",
            "Scores are not hiring probabilities and inconsistency observations are not fraud findings.",
            "Missing or null values remain unavailable and are not inferred.",
        ],
    }


def _document_payload(payload: dict, metadata: dict | None) -> dict:
    if not metadata:
        return payload
    return {**payload, "_report_metadata": metadata}


def _neutralize_csv(text: str) -> str:
    return "'" + text if text and text[0] in "=+-@" else text


@lru_cache(maxsize=1)
def _pdf_font() -> str:
    candidates = [
        Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "segoeui.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for path in candidates:
        if path.is_file():
            try:
                pdfmetrics.registerFont(TTFont("CVAnalyzerSans", str(path)))
                return "CVAnalyzerSans"
            except Exception:
                continue
    return "Helvetica"


def _safe_text(value: object) -> str:
    text = str(value)
    if _pdf_font() == "Helvetica":
        return text.encode("latin-1", errors="replace").decode("latin-1")
    return text


def _paragraph(value: object, style: ParagraphStyle) -> Paragraph:
    text = escape(_safe_text(value)).replace("\n", "<br/>")
    return Paragraph(text or "Unavailable", style)


def _flatten(value: object, prefix: str = "") -> list[tuple[str, str, str]]:
    if value is None:
        return [("Data", prefix or "Value", "Unavailable")]
    if isinstance(value, dict):
        if not value:
            return [("Data", prefix or "Value", "Unavailable")]
        rows: list[tuple[str, str, str]] = []
        for key, item in value.items():
            rows.extend(_flatten(item, f"{prefix}.{key}" if prefix else str(key)))
        return rows
    if isinstance(value, list):
        if not value:
            return [("Data", prefix or "Value", "Unavailable")]
        if all(not isinstance(item, (dict, list)) for item in value):
            return [("Data", prefix or "Value", "\n".join(_safe_text(item) for item in value))]
        rows: list[tuple[str, str, str]] = []
        for index, item in enumerate(value):
            rows.extend(_flatten(item, f"{prefix}[{index}]"))
        return rows
    parts = prefix.split(".", 1)
    return [(parts[0] if parts else "Data", parts[1] if len(parts) == 2 else (prefix or "Value"), _safe_text(value))]


def _decorate_pdf(canvas, doc, title: str) -> None:
    canvas.saveState()
    font = _pdf_font()
    width, height = letter
    canvas.setFont(font, 8)
    canvas.setFillColor(colors.HexColor("#475569"))
    canvas.drawString(doc.leftMargin, height - 0.42 * inch, "CV Analyzer")
    canvas.drawRightString(width - doc.rightMargin, height - 0.42 * inch, _safe_text(title)[:90])
    canvas.setStrokeColor(colors.HexColor("#cbd5e1"))
    canvas.line(doc.leftMargin, height - 0.5 * inch, width - doc.rightMargin, height - 0.5 * inch)
    canvas.drawString(doc.leftMargin, 0.32 * inch, "Review-required research-system output")
    canvas.drawRightString(width - doc.rightMargin, 0.32 * inch, f"Page {doc.page}")
    canvas.restoreState()


def _build_pdf(payload: dict, title: str, metadata: dict | None = None) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=0.55 * inch, leftMargin=0.55 * inch, topMargin=0.72 * inch, bottomMargin=0.58 * inch)
    font = _pdf_font()
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="CVTitle", parent=styles["Title"], fontName=font, alignment=TA_LEFT, fontSize=22, leading=27, textColor=colors.HexColor("#172554"), spaceAfter=8))
    styles.add(ParagraphStyle(name="CVHeading", parent=styles["Heading2"], fontName=font, fontSize=12, leading=15, textColor=colors.HexColor("#1e3a8a"), spaceBefore=10, spaceAfter=5))
    styles.add(ParagraphStyle(name="CVBody", parent=styles["BodyText"], fontName=font, fontSize=9, leading=12, spaceAfter=4))
    styles.add(ParagraphStyle(name="CVSmall", parent=styles["BodyText"], fontName=font, fontSize=8, leading=10, textColor=colors.HexColor("#475569")))
    story = [
        _paragraph("CV Analyzer", styles["CVSmall"]),
        _paragraph(title, styles["CVTitle"]),
        _paragraph("Professional report of authorized persisted data", styles["CVBody"]),
        Spacer(1, 6),
        _paragraph("Executive summary", styles["CVHeading"]),
        _paragraph("This report is an authorized snapshot of CV Analyzer research-system evidence. It preserves unavailable values and does not add predictions, historical trends, hiring probabilities, or fraud findings.", styles["CVBody"]),
    ]
    metadata = metadata or payload.get("_report_metadata") or {}
    metadata_rows = [
        ["Brand", metadata.get("brand", "CV Analyzer")],
        ["Report type", metadata.get("report_type", title)],
        ["Generated at", metadata.get("generated_at", "Unavailable")],
        ["Authorized subject", metadata.get("authorized_subject", "Authorized account")],
        ["Human review", "Required" if metadata.get("human_review_required", True) else "Not specified"],
    ]
    story.append(_paragraph("Report metadata", styles["CVHeading"]))
    metadata_table_rows = [[_paragraph("Field", styles["CVBody"]), _paragraph("Value", styles["CVBody"])]] + [[_paragraph(key, styles["CVBody"]), _paragraph(value, styles["CVBody"])] for key, value in metadata_rows]
    metadata_table = LongTable(metadata_table_rows, colWidths=[1.75 * inch, 5.65 * inch], repeatRows=1)
    metadata_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbeafe")),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(metadata_table)
    story.append(_paragraph("Persisted data and evidence", styles["CVHeading"]))
    rows = [[_paragraph("Section", styles["CVBody"]), _paragraph("Field", styles["CVBody"]), _paragraph("Value", styles["CVBody"])]]
    report_payload = {key: value for key, value in payload.items() if key != "_report_metadata"}
    for section, field, value in _flatten(report_payload):
        rows.append([_paragraph(section, styles["CVSmall"]), _paragraph(field, styles["CVSmall"]), _paragraph(value, styles["CVSmall"])])
    table = LongTable(rows, colWidths=[1.15 * inch, 2.05 * inch, 4.2 * inch], repeatRows=1, splitByRow=1)
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbeafe")), ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")])]))
    story.append(table)
    limitations = metadata.get("limitations") or ["All model-derived outputs require human review."]
    story.append(_paragraph("Interpretation and limitations", styles["CVHeading"]))
    for item in limitations:
        story.append(_paragraph(f"• {item}", styles["CVBody"]))
    doc.build(story, onFirstPage=lambda canvas, document: _decorate_pdf(canvas, document, title), onLaterPages=lambda canvas, document: _decorate_pdf(canvas, document, title))
    return buffer.getvalue()


def serialize_payload(payload: dict, fmt: str, title: str, metadata: dict | None = None) -> tuple[bytes, str, str]:
    document = _document_payload(payload, metadata)
    if fmt == "json":
        return json.dumps(document, ensure_ascii=False, indent=2, default=str).encode("utf-8"), "application/json", "json"
    if fmt == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["field", "value"])
        for key, value in document.items():
            text = json.dumps(value, ensure_ascii=False, default=str) if isinstance(value, (dict, list)) else str(value)
            writer.writerow([key, _neutralize_csv(text)])
        return output.getvalue().encode("utf-8-sig"), "text/csv", "csv"
    if fmt == "pdf":
        return _build_pdf(document, title, metadata), "application/pdf", "pdf"
    raise ValueError("Unsupported report format")
