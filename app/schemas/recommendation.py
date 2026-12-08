from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RecommendationGenerateRequest(BaseModel):
    top_k: int = Field(default=10, ge=1, le=50)
    location: str | None = None
    employment_type: str | None = None
    title: str | None = None


class RecommendationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    candidate_id: UUID
    resume_id: UUID | None
    job_id: UUID
    run_id: UUID | None
    rank: int | None
    model_version: str
    output: dict
    review_status: str
    resume_version: int | None
    job_version: int | None
    catalog_version: str | None
    stale: bool
    stale_reason: str | None
    created_at: datetime
    updated_at: datetime


class RecommendationList(BaseModel):
    items: list[RecommendationRead] = Field(default_factory=list)
    total: int
    offset: int
    limit: int
    run_id: UUID | None = None
