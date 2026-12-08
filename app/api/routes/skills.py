from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models import User
from app.repositories.skills import SkillRepository
from app.schemas.skill import SkillList, SkillRead

router = APIRouter(prefix="/api/v1/skills", tags=["skills"])


@router.get("", response_model=SkillList)
def list_skills(q: str | None = None, offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    items, total = SkillRepository(session).search(q, offset, limit)
    return SkillList(items=items, total=total, offset=offset, limit=limit)


@router.get("/{skill_id}", response_model=SkillRead)
def get_skill(skill_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    skill = SkillRepository(session).get(skill_id)
    if skill is None:
        raise HTTPException(status_code=404, detail="Skill not found")
    return skill
