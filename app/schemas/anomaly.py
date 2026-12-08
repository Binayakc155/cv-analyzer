from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AnomalyAnalyzeRequest(BaseModel):
    application_id: UUID | None = None
    reference_date: datetime | None = None


class AnomalyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    resume_id: UUID
    application_id: UUID | None
    model_version: str
    flags: dict
    review_status: str
    extraction_version: str | None
    resume_version: int | None
    reference_date: datetime | None
    stale: bool
    stale_reason: str | None
    created_at: datetime
    updated_at: datetime


class AnomalyList(BaseModel):
    items: list[AnomalyRead] = Field(default_factory=list)
    total: int
    offset: int
    limit: int
