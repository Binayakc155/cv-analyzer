from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ResumeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    original_filename: str
    mime_type: str | None
    file_size_bytes: int
    content_sha256: str
    extraction_status: str
    human_review_status: str
    created_at: datetime
    storage_available: bool = True


class ResumeList(BaseModel):
    items: list[ResumeRead]
    total: int
    offset: int
    limit: int


class ExtractionRead(BaseModel):
    resume_id: UUID
    status: str
    extracted_data: dict
    extracted_text: str | None
    model_provenance: dict
    processing_seconds: float | None
    review_required: bool
    warnings: list[str] = []
