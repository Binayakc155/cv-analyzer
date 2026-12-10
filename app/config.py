import os
from functools import lru_cache
from urllib.parse import urlsplit, urlunsplit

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
    app_database_name: str = "cv_analyzer"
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
    # Phase 14H-1 research integration is opt-in and disabled by default.
    experimental_core_ai_enabled: bool = False
    experimental_screening_enabled: bool = False
    experimental_integrity_enabled: bool = False
    experimental_manifest_path: str = "evaluation/phase14g/manifests/frozen_model_manifest_v1.json"
    experimental_model_cache_entries: int = 2
    experimental_max_concurrency: int = 1

    def validate_production(self) -> None:
        """Reject unsafe defaults when the API is explicitly started in production mode."""
        if self.app_env.lower() not in {"production", "prod"}:
            return
        if not self.database_url:
            raise RuntimeError("DATABASE_URL must be configured in production")
        if not self.jwt_secret_key or self.jwt_secret_key == "change-me-in-development-only" or len(self.jwt_secret_key) < 32:
            raise RuntimeError("JWT_SECRET_KEY must be a strong non-default secret in production")
        database_user = urlsplit(self.database_url.replace("postgresql+psycopg", "postgresql")).username
        if database_user and database_user.lower() in {"postgres", "admin", "administrator"}:
            raise RuntimeError("The API must use a scoped PostgreSQL application role in production")
        if "*" in {item.strip() for item in self.cors_origins.split(",") if item.strip()}:
            raise RuntimeError("Wildcard CORS origins are not allowed with credentials in production")

    @classmethod
    def from_environment(cls) -> "Settings":
        if load_dotenv is not None:
            load_dotenv()
        app_env = os.getenv("APP_ENV", "development")
        database_url = os.getenv("DATABASE_URL", "").strip()
        # Local setup historically stored the scoped role URL only for the isolated
        # test database. Derive the application database URL only in non-production
        # when DATABASE_URL is empty; never use this fallback for production.
        if not database_url and app_env.lower() not in {"production", "prod"}:
            test_database_url = os.getenv("TEST_DATABASE_URL", "").strip()
            app_database_name = os.getenv("APP_DATABASE_NAME", "cv_analyzer").strip()
            if test_database_url and app_database_name:
                normalized = test_database_url.replace("postgresql+psycopg", "postgresql", 1)
                parsed = urlsplit(normalized)
                if parsed.scheme and parsed.hostname:
                    database_url = urlunsplit(
                        (
                            parsed.scheme,
                            parsed.netloc,
                            f"/{app_database_name}",
                            parsed.query,
                            parsed.fragment,
                        )
                    ).replace("postgresql://", "postgresql+psycopg://", 1)
                    os.environ["DATABASE_URL"] = database_url
        values = {
            "app_name": os.getenv("APP_NAME", "CV Analyzer API"),
            "app_env": app_env,
            "debug": os.getenv("DEBUG", "false").lower() in {"1", "true", "yes", "on"},
            "api_prefix": os.getenv("API_PREFIX", ""),
            "database_url": database_url,
            "app_database_name": os.getenv("APP_DATABASE_NAME", "cv_analyzer"),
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
            "experimental_core_ai_enabled": os.getenv("EXPERIMENTAL_CORE_AI_ENABLED", "false").lower() in {"1", "true", "yes", "on"},
            "experimental_screening_enabled": os.getenv("EXPERIMENTAL_SCREENING_ENABLED", "false").lower() in {"1", "true", "yes", "on"},
            "experimental_integrity_enabled": os.getenv("EXPERIMENTAL_INTEGRITY_ENABLED", "false").lower() in {"1", "true", "yes", "on"},
            "experimental_manifest_path": os.getenv("EXPERIMENTAL_MANIFEST_PATH", "evaluation/phase14g/manifests/frozen_model_manifest_v1.json"),
            "experimental_model_cache_entries": int(os.getenv("EXPERIMENTAL_MODEL_CACHE_ENTRIES", "2")),
            "experimental_max_concurrency": int(os.getenv("EXPERIMENTAL_MAX_CONCURRENCY", "1")),
        }
        return cls(**values)


@lru_cache
def get_settings() -> Settings:
    return Settings.from_environment()


settings = get_settings()
