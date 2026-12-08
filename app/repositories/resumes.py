from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Resume


class ResumeRepository:
    def __init__(self, session: Session):
        self.session = session

    def by_id_for_owner(self, resume_id: UUID, owner_id: UUID) -> Resume | None:
        return self.session.scalar(select(Resume).where(Resume.id == resume_id, Resume.candidate_id == owner_id))

    def duplicate_for_owner(self, owner_id: UUID, checksum: str) -> Resume | None:
        return self.session.scalar(select(Resume).where(Resume.candidate_id == owner_id, Resume.content_sha256 == checksum))

    def list_for_owner(self, owner_id: UUID, offset: int, limit: int) -> tuple[list[Resume], int]:
        query = select(Resume).where(Resume.candidate_id == owner_id).order_by(Resume.created_at.desc()).offset(offset).limit(limit)
        return list(self.session.scalars(query).all()), self.session.scalar(select(func.count()).select_from(Resume).where(Resume.candidate_id == owner_id)) or 0
