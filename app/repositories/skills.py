from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Job, Skill


class SkillRepository:
    def __init__(self, session: Session):
        self.session = session

    def search(self, query: str | None, offset: int, limit: int) -> tuple[list[Skill], int]:
        statement = select(Skill)
        count = select(func.count()).select_from(Skill)
        if query:
            pattern = f"%{query}%"
            statement = statement.where(Skill.canonical_name.ilike(pattern))
            count = count.where(Skill.canonical_name.ilike(pattern))
        return list(self.session.scalars(statement.order_by(Skill.canonical_name).offset(offset).limit(limit)).all()), self.session.scalar(count) or 0

    def get(self, skill_id: UUID) -> Skill | None:
        return self.session.get(Skill, skill_id)
