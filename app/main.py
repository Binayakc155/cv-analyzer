from contextlib import asynccontextmanager
import logging
import re

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config import settings
from app.database.session import engine
from app.api.routes.auth import router as auth_router
from app.api.routes.resumes import router as resume_router
from app.api.routes.skills import router as skill_router
from app.api.routes.resume_skills import router as resume_skill_router
from app.api.routes.jobs import router as job_router
from app.api.routes.matching import router as matching_router
from app.api.routes.applications import router as application_router, job_router as job_application_router
from app.api.routes.rankings import router as ranking_router
from app.api.routes.anomalies import router as anomaly_router
from app.api.routes.recommendations import router as recommendation_router
from app.api.routes.skill_gaps import router as skill_gap_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.reports import router as report_router
from app.api.routes.admin import router as admin_router
from app.api.routes.experimental_core_ai import router as experimental_core_ai_router


logger = logging.getLogger(__name__)


def _safe_database_error(error: BaseException) -> str:
    message = str(error)
    message = re.sub(r"(?i)(postgres(?:ql)?(?:\+\w+)?://)[^\s@]+@", r"\1[REDACTED]@", message)
    message = re.sub(r"(?i)(password|passwd|pwd|secret|token|api[_-]?key)\s*[:=]\s*[^\s,;]+", r"\1=[REDACTED]", message)
    return message[:500]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.validate_auth_configuration()
    settings.validate_email_auth_configuration()
    settings.validate_storage_configuration()
    settings.validate_database_target()
    settings.validate_production()
    yield


app = FastAPI(title=settings.app_name, debug=settings.debug, version="0.1.0", lifespan=lifespan)
if settings.cors_origins:
    app.add_middleware(CORSMiddleware, allow_origins=[origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()], allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"], allow_headers=["Authorization", "Content-Type"])
app.include_router(auth_router)
app.include_router(resume_router)
app.include_router(skill_router)
app.include_router(resume_skill_router)
app.include_router(job_router)
app.include_router(matching_router)
app.include_router(application_router)
app.include_router(job_application_router)
app.include_router(ranking_router)
app.include_router(anomaly_router)
app.include_router(recommendation_router)
app.include_router(skill_gap_router)
app.include_router(dashboard_router)
app.include_router(report_router)
app.include_router(admin_router)
app.include_router(experimental_core_ai_router)


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    """Return a lightweight liveness response without loading models or databases."""
    return {"status": "ok", "service": settings.app_name, "phase": "12K"}


@app.get("/health/database", tags=["system"])
def database_health() -> dict[str, str]:
    """Check database readiness without exposing credentials or query data."""
    if engine is None:
        return {"status": "unconfigured", "database": "not_ready"}
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ok", "database": "ready"}
    except Exception as error:
        if settings.app_env.lower() in {"rehearsal", "test", "testing"}:
            logger.warning(
                "Database health probe failed: exception_type=%s safe_error=%s",
                type(error).__name__,
                _safe_database_error(error),
            )
        return {"status": "unavailable", "database": "not_ready"}
