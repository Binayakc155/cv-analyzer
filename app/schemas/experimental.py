from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ExperimentalScreeningRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resume_id: UUID
    job_id: UUID


class ExperimentalIntegrityRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resume_id: UUID
    application_id: UUID | None = None


class ExperimentalRankingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    top_k: int = Field(default=50, ge=1, le=50)
