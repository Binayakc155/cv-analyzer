import os
from functools import lru_cache

from pydantic import BaseModel

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional in minimal runtime environments
    load_dotenv = None


class Settings(BaseModel):
    app_name: str = "CV Analyzer API"
    app_env: str = "development"
    debug: bool = False
    api_prefix: str = ""
    database_url: str = ""
    model_root: str | None = None
    jwt_secret_key: str = "change-me-in-development-only"
    jwt_issuer: str = "cv-analyzer"
    jwt_audience: str = "cv-analyzer-api"
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    cors_origins: str = ""
    resume_storage_root: str = ".data/resumes"
    max_resume_bytes: int = 10 * 1024 * 1024
    max_extracted_text_chars: int = 500_000
    max_docx_uncompressed_bytes: int = 50 * 1024 * 1024
    max_extraction_seconds: int = 60
    max_extraction_concurrency: int = 1
    report_storage_root: str = ".data/reports"
    max_report_bytes: int = 20 * 1024 * 1024

    @classmethod
    def from_environment(cls) -> "Settings":
        if load_dotenv is not None:
            load_dotenv()
        values = {
            "app_name": os.getenv("APP_NAME", "CV Analyzer API"),
            "app_env": os.getenv("APP_ENV", "development"),
            "debug": os.getenv("DEBUG", "false").lower() in {"1", "true", "yes", "on"},
            "api_prefix": os.getenv("API_PREFIX", ""),
            "database_url": os.getenv(
                "DATABASE_URL", ""
            ),
            "model_root": os.getenv("MODEL_ROOT") or None,
            "jwt_secret_key": os.getenv("JWT_SECRET_KEY", "change-me-in-development-only"),
            "jwt_issuer": os.getenv("JWT_ISSUER", "cv-analyzer"),
            "jwt_audience": os.getenv("JWT_AUDIENCE", "cv-analyzer-api"),
            "access_token_minutes": int(os.getenv("ACCESS_TOKEN_MINUTES", "15")),
            "refresh_token_days": int(os.getenv("REFRESH_TOKEN_DAYS", "7")),
            "cors_origins": os.getenv("CORS_ORIGINS", ""),
            "resume_storage_root": os.getenv("RESUME_STORAGE_ROOT", ".data/resumes"),
            "max_resume_bytes": int(os.getenv("MAX_RESUME_BYTES", str(10 * 1024 * 1024))),
            "max_extracted_text_chars": int(os.getenv("MAX_EXTRACTED_TEXT_CHARS", "500000")),
            "max_docx_uncompressed_bytes": int(os.getenv("MAX_DOCX_UNCOMPRESSED_BYTES", str(50 * 1024 * 1024))),
            "max_extraction_seconds": int(os.getenv("MAX_EXTRACTION_SECONDS", "60")),
            "max_extraction_concurrency": int(os.getenv("MAX_EXTRACTION_CONCURRENCY", "1")),
            "report_storage_root": os.getenv("REPORT_STORAGE_ROOT", ".data/reports"),
            "max_report_bytes": int(os.getenv("MAX_REPORT_BYTES", str(20 * 1024 * 1024))),
        }
        return cls(**values)


@lru_cache
def get_settings() -> Settings:
    return Settings.from_environment()


settings = get_settings()
