from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SkillGapAnalyzeRequest(BaseModel):
    resume_id: UUID
    job_id: UUID


class SkillGapConfirmationItem(BaseModel):
    skill_key: str = Field(min_length=1, max_length=200)
    decision: str = Field(pattern="^(confirm_learning_need|already_possessed|uncertain|decline_optional)$")
    note: str | None = Field(default=None, max_length=500)


class SkillGapConfirmationRequest(BaseModel):
    confirmations: list[SkillGapConfirmationItem] = Field(min_length=1, max_length=100)


class SkillGapRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    candidate_id: UUID
    resume_id: UUID | None
    job_id: UUID
    model_version: str
    output: dict
    verification_status: str
    resume_version: int | None
    job_version: int | None
    stale: bool
    stale_reason: str | None
    created_at: datetime
    updated_at: datetime


class SkillGapList(BaseModel):
    items: list[SkillGapRead] = Field(default_factory=list)
    total: int
    offset: int
    limit: int


class RoadmapRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    candidate_id: UUID
    job_id: UUID | None
    skill_gap_result_id: UUID | None
    knowledge_graph_version: str
    output: dict
    review_status: str
    resume_version: int | None
    job_version: int | None
    stale: bool
    stale_reason: str | None
    created_at: datetime
    updated_at: datetime


class RoadmapProgressRequest(BaseModel):
    status: str = Field(pattern="^(not_started|in_progress|completed)$")
