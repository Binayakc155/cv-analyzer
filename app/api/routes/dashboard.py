from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_roles
from app.database.session import get_db
from app.models import User
from app.services.dashboard_service import admin_dashboard, candidate_dashboard, employer_dashboard

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])

@router.get("/candidate")
def get_candidate_dashboard(start: datetime | None = Query(None), end: datetime | None = Query(None), user: User = Depends(require_roles("candidate")), session: Session = Depends(get_db)):
    return candidate_dashboard(session, user, start, end)

@router.get("/employer")
def get_employer_dashboard(start: datetime | None = Query(None), end: datetime | None = Query(None), user: User = Depends(require_roles("employer")), session: Session = Depends(get_db)):
    return employer_dashboard(session, user, start, end)

@router.get("/admin")
def get_admin_dashboard(user: User = Depends(require_roles("administrator")), session: Session = Depends(get_db)):
    return admin_dashboard(session)
