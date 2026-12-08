from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


REPORT_TYPES = {
    "resume_analysis", "extracted_skills", "resume_matching", "resume_inconsistency",
    "job_recommendation", "skill_gap_analysis", "learning_roadmap", "candidate_ranking",
    "employer_analytics", "admin_health", "candidate_dashboard", "employer_dashboard",
}


class ReportGenerateRequest(BaseModel):
    report_type: str = Field(min_length=3, max_length=64)
    format: str = Field(default="json", pattern="^(json|pdf|csv)$")
    resume_id: UUID | None = None
    job_id: UUID | None = None
    analysis_id: UUID | None = None
    roadmap_id: UUID | None = None
    from_date: datetime | None = None
    to_date: datetime | None = None


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    report_type: str
    report_format: str
    status: str
    source_ids: dict
    authorization_scope: dict
    source_versions: dict
    content_sha256: str | None
    file_size_bytes: int | None
    content_type: str | None
    stale: bool
    stale_reason: str | None
    created_at: datetime
    updated_at: datetime
