from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SkillRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    canonical_name: str
    skill_key: str
    taxonomy_version: str | None
    metadata_json: dict


class SkillList(BaseModel):
    items: list[SkillRead]
    total: int
    offset: int
    limit: int


class JobCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=255)
    description: str = Field(min_length=1)
    location: str | None = Field(default=None, max_length=200)
    employment_type: str | None = Field(default=None, max_length=64)
    status: str = Field(default="draft", pattern="^(draft|published|closed)$")


class JobUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, min_length=1)
    location: str | None = Field(default=None, max_length=200)
    employment_type: str | None = Field(default=None, max_length=64)
    status: str | None = Field(default=None, pattern="^(draft|published|closed)$")


class JobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    employer_id: UUID
    title: str
    description: str
    location: str | None
    employment_type: str | None
    status: str
    content_version: int
    created_at: datetime
    updated_at: datetime


class ExtractionResponse(BaseModel):
    resource_id: UUID
    status: str
    result: dict


class JobRequirementReview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    verification_status: str = Field(pattern="^(confirmed|unverified|review_required)$")
    requirement_type: str | None = Field(default=None, pattern="^(mandatory|preferred|optional)$")


class MatchingRequest(BaseModel):
    resume_id: UUID
    job_id: UUID
    mode: str = Field(default="fast", pattern="^(fast|hybrid)$")


class MatchRead(BaseModel):
    id: UUID
    resume_id: UUID | None
    job_id: UUID | None
    model_version: str
    output: dict
    human_review_status: str
    score: float | None
    created_at: datetime
