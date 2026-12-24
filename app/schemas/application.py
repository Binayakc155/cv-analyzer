from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ApplicationCreate(BaseModel):
    job_id: UUID
    resume_id: UUID | None


class CandidateScreeningRead(BaseModel):
    name: str | None = None
    professional_title: str | None = None
    education: str | None = None
    experience: str | None = None
    skills: list[str] = []
    evidence: list[dict] = []
    resume_id: UUID | None = None
    resume_filename: str | None = None
    resume_available: bool = False
    extraction_status: str | None = None


class ApplicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    candidate_id: UUID
    job_id: UUID
    resume_id: UUID
    status: str
    human_review_status: str
    shared_at: datetime
    withdrawn_at: datetime | None
    created_at: datetime
    updated_at: datetime
    candidate: CandidateScreeningRead | None = None


class ScoreRead(BaseModel):
    match_id: UUID
    score: float | None
    output: dict
    human_review_status: str


class RankingCreate(BaseModel):
    top_k: int = 50


class RankingRunRead(BaseModel):
    id: UUID
    job_id: UUID
    model_version: str
    status: str
    top_k: int
    created_at: datetime


class RankingResultRead(BaseModel):
    id: UUID
    ranking_run_id: UUID
    candidate_id: UUID
    application_id: UUID | None
    rank: int
    score: float | None
    retrieval_rank: int | None
    output: dict
