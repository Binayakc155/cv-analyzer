import os
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qs, urlsplit, urlunsplit

from pydantic import BaseModel
from sqlalchemy.engine import URL

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional in minimal runtime environments
    load_dotenv = None


class Settings(BaseModel):
    app_name: str = "CV Analyzer API"
    app_env: str = "development"
    debug: bool = False
    api_prefix: str = ""
    database_target: str = "local"
    database_url: str = ""
    cloud_database_url: str = ""
    cloud_database_host: str = ""
    cloud_database_port: int = 5432
    cloud_database_name: str = "postgres"
    cloud_database_user: str = ""
    cloud_database_password: str = ""
    cloud_database_ca_path: str = ""
    database_connect_timeout: int = 10
    database_pool_size: int = 3
    database_max_overflow: int = 2
    database_pool_timeout: int = 30
    database_pool_recycle: int = 1800
    app_database_name: str = "cv_analyzer"
    model_root: str | None = None
    jwt_secret_key: str = "change-me-in-development-only"
    jwt_issuer: str = "cv-analyzer"
    jwt_audience: str = "cv-analyzer-api"
    auth_provider_mode: str = "local"
    supabase_project_ref: str = ""
    supabase_url: str = ""
    supabase_issuer: str = ""
    supabase_jwks_url: str = ""
    supabase_jwt_audience: str = "authenticated"
    supabase_publishable_key: str = ""
    supabase_auth_timeout_seconds: int = 5
    email_auth_enabled: bool = False
    auth_email_delivery: str = "mock"
    auth_email_from: str = "no-reply@cv-analyzer.local"
    auth_email_base_url: str = "http://127.0.0.1:3000"
    auth_email_token_ttl_minutes: int = 30
    auth_email_min_resend_seconds: int = 60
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
    storage_backend: str = "local"
    supabase_storage_server_key: str = ""
    supabase_storage_resumes_bucket: str = "resumes"
    supabase_storage_reports_bucket: str = "reports"
    supabase_storage_signed_url_ttl_seconds: int = 300
    supabase_storage_timeout_seconds: int = 10
    # Phase 14H-1 research integration is opt-in and disabled by default.
    experimental_core_ai_enabled: bool = False
    experimental_screening_enabled: bool = False
    experimental_integrity_enabled: bool = False
    experimental_manifest_path: str = "evaluation/phase14g/manifests/frozen_model_manifest_v1.json"
    experimental_model_cache_entries: int = 2
    experimental_max_concurrency: int = 1

    def runtime_database_password(self) -> str:
        """Return only the scoped runtime password for the selected target."""
        if self.database_target.strip().lower() in {"cloud", "supabase"}:
            if self.cloud_database_password:
                return self.cloud_database_password
            embedded = self.cloud_database_url or self.database_url
            parsed = urlsplit(embedded.replace("postgresql+psycopg", "postgresql", 1)) if embedded else None
            return parsed.password if parsed and parsed.password else ""
        return os.getenv("POSTGRES_APP_PASSWORD", "")

    def resolved_database_url(self) -> str:
        """Resolve the selected database without silently falling back across targets."""
        target = self.database_target.strip().lower()
        if target in {"cloud", "supabase"}:
            if self.cloud_database_url:
                return self.cloud_database_url
            if not self.cloud_database_host or not self.cloud_database_user or not self.cloud_database_name:
                return self.database_url
            query = {"sslmode": "verify-full"}
            if self.cloud_database_ca_path:
                query["sslrootcert"] = self.cloud_database_ca_path
            return URL.create(
                "postgresql+psycopg",
                username=self.cloud_database_user,
                host=self.cloud_database_host,
                port=self.cloud_database_port,
                database=self.cloud_database_name,
                query=query,
            ).render_as_string(hide_password=True)
        if target == "test":
            return self.database_url or os.getenv("TEST_DATABASE_URL", "").strip()
        return self.database_url

    def validate_database_target(self, *, require_runtime_password: bool = True) -> None:
        """Reject ambiguous or unsafe database target selection.

        Cloud connections are deliberately opt-in.  A test URL may only point
        at a loopback host so an automated test run cannot silently mutate a
        remote database.
        """
        target = self.database_target.strip().lower()
        if target not in {"local", "test", "cloud", "supabase"}:
            raise RuntimeError("DATABASE_TARGET must be local, test, or cloud")

        selected_url = self.resolved_database_url()
        parsed = urlsplit(selected_url.replace("postgresql+psycopg", "postgresql", 1)) if selected_url else None
        host = parsed.hostname.lower() if parsed and parsed.hostname else None
        loopback = host in {"localhost", "127.0.0.1", "::1"}

        if target in {"local", "test"} and selected_url and not loopback:
            raise RuntimeError("Local and test database targets must use a loopback PostgreSQL host")
        if target == "test" and not selected_url:
            raise RuntimeError("TEST_DATABASE_URL must be selected explicitly for the test database target")
        if target in {"cloud", "supabase"}:
            if not selected_url or not parsed or not parsed.hostname:
                raise RuntimeError("Cloud database connection settings are not configured")
            if loopback:
                raise RuntimeError("The cloud database target cannot use a loopback PostgreSQL host")
            sslmode = parse_qs(parsed.query).get("sslmode", [""])[0].lower()
            if sslmode != "verify-full":
                raise RuntimeError("Cloud database TLS must use sslmode=verify-full")
            ca_path = self.cloud_database_ca_path or parse_qs(parsed.query).get("sslrootcert", [""])[0]
            if not ca_path or not Path(ca_path).is_file():
                raise RuntimeError("A trusted Supabase CA certificate is required for cloud database TLS")
            if require_runtime_password and not self.runtime_database_password():
                raise RuntimeError("The scoped cloud runtime database password is not configured")

    def validate_production(self) -> None:
        """Reject unsafe defaults when the API is explicitly started in production mode."""
        self.validate_database_target()
        self.validate_email_auth_configuration()
        if self.app_env.lower() not in {"production", "prod"}:
            return
        selected_url = self.resolved_database_url()
        if not selected_url:
            raise RuntimeError("A database connection must be configured in production")
        if not self.jwt_secret_key or self.jwt_secret_key == "change-me-in-development-only" or len(self.jwt_secret_key) < 32:
            raise RuntimeError("JWT_SECRET_KEY must be a strong non-default secret in production")
        database_user = urlsplit(selected_url.replace("postgresql+psycopg", "postgresql")).username
        if database_user and database_user.lower() in {"postgres", "admin", "administrator"}:
            raise RuntimeError("The API must use a scoped PostgreSQL application role in production")
        if "*" in {item.strip() for item in self.cors_origins.split(",") if item.strip()}:
            raise RuntimeError("Wildcard CORS origins are not allowed with credentials in production")

    def validate_auth_configuration(self) -> None:
        """Validate the selected authentication provider without fallback."""
        mode = self.auth_provider_mode.strip().lower()
        if mode not in {"local", "supabase"}:
            raise RuntimeError("AUTH_PROVIDER_MODE must be local or supabase")
        if mode != "supabase":
            return
        if not self.supabase_project_ref or not self.supabase_project_ref.replace("-", "").isalnum():
            raise RuntimeError("SUPABASE_PROJECT_REF is required for Supabase authentication")
        for name, value in (("SUPABASE_URL", self.supabase_url), ("SUPABASE_ISSUER", self.supabase_issuer), ("SUPABASE_JWKS_URL", self.supabase_jwks_url)):
            if not value.startswith("https://"):
                raise RuntimeError(f"{name} must use HTTPS for Supabase authentication")
        if not self.supabase_jwt_audience.strip():
            raise RuntimeError("SUPABASE_JWT_AUDIENCE must not be empty")

    def validate_email_auth_configuration(self) -> None:
        if not self.email_auth_enabled:
            return
        if self.auth_email_delivery not in {"mock", "smtp"}:
            raise RuntimeError("AUTH_EMAIL_DELIVERY must be mock or smtp")
        if not self.auth_email_base_url.startswith(("http://", "https://")):
            raise RuntimeError("AUTH_EMAIL_BASE_URL must use an HTTP(S) URL")
        if self.app_env.lower() in {"production", "prod"}:
            if self.auth_email_delivery == "mock":
                raise RuntimeError("Mock email delivery is not allowed in production")
            if not self.auth_email_base_url.startswith("https://"):
                raise RuntimeError("AUTH_EMAIL_BASE_URL must use HTTPS in production")

    def validate_storage_configuration(self) -> None:
        backend = self.storage_backend.strip().lower()
        if backend not in {"local", "supabase"}:
            raise RuntimeError("STORAGE_BACKEND must be local or supabase")
        if backend != "supabase":
            return
        if not self.supabase_url.startswith("https://"):
            raise RuntimeError("SUPABASE_URL must use HTTPS for Supabase Storage")
        if not self.supabase_storage_server_key:
            raise RuntimeError("SUPABASE_STORAGE_SERVER_KEY is required for Supabase Storage")
        if self.supabase_storage_server_key == self.supabase_publishable_key:
            raise RuntimeError("Supabase Storage server key must not be the browser publishable key")
        if not self.supabase_storage_resumes_bucket or not self.supabase_storage_reports_bucket:
            raise RuntimeError("Supabase Storage bucket names are required")
        if not 60 <= self.supabase_storage_signed_url_ttl_seconds <= 900:
            raise RuntimeError("Supabase Storage signed URL TTL must be between 60 and 900 seconds")

    @classmethod
    def from_environment(cls) -> "Settings":
        if load_dotenv is not None:
            load_dotenv()
        app_env = os.getenv("APP_ENV", "development")
        configured_target = os.getenv("DATABASE_TARGET", "").strip().lower()
        database_target = configured_target or ("test" if app_env.lower() in {"test", "testing"} else "local")
        database_url = os.getenv("DATABASE_URL", "").strip()
        test_database_url = os.getenv("TEST_DATABASE_URL", "").strip()
        # The historical development convenience fallback is retained only for
        # local loopback PostgreSQL. It must never turn a cloud test URL into an
        # application URL.
        cloud_database_url = os.getenv("CLOUD_DATABASE_URL", "").strip()
        cloud_database_host = os.getenv("CLOUD_DATABASE_HOST", "").strip()
        cloud_database_user = os.getenv("CLOUD_DATABASE_USER", os.getenv("POSTGRES_APP_USER", "")).strip()
        cloud_database_password = os.getenv("CLOUD_DATABASE_PASSWORD", "").strip()
        if database_target in {"cloud", "supabase"}:
            database_url = cloud_database_url or database_url
        elif not database_url and database_target == "test" and test_database_url:
            database_url = test_database_url
        elif not database_url and database_target == "local" and app_env.lower() not in {"production", "prod"}:
            app_database_name = os.getenv("APP_DATABASE_NAME", "cv_analyzer").strip()
            if test_database_url and app_database_name:
                normalized = test_database_url.replace("postgresql+psycopg", "postgresql", 1)
                parsed = urlsplit(normalized)
                if parsed.scheme and parsed.hostname and parsed.hostname.lower() in {"localhost", "127.0.0.1", "::1"}:
                    database_url = urlunsplit(
                        (
                            parsed.scheme,
                            parsed.netloc,
                            f"/{app_database_name}",
                            parsed.query,
                            parsed.fragment,
                        )
                    ).replace("postgresql://", "postgresql+psycopg://", 1)
                    # Preserve compatibility with existing integration-test
                    # markers while remaining strictly local-only. Cloud mode
                    # never enters this branch.
                    os.environ["DATABASE_URL"] = database_url
        values = {
            "app_name": os.getenv("APP_NAME", "CV Analyzer API"),
            "app_env": app_env,
            "debug": os.getenv("DEBUG", "false").lower() in {"1", "true", "yes", "on"},
            "api_prefix": os.getenv("API_PREFIX", ""),
            "database_target": database_target,
            "database_url": database_url,
            "cloud_database_url": cloud_database_url,
            "cloud_database_host": cloud_database_host,
            "cloud_database_port": int(os.getenv("CLOUD_DATABASE_PORT", "5432")),
            "cloud_database_name": os.getenv("CLOUD_DATABASE_NAME", "postgres").strip(),
            "cloud_database_user": cloud_database_user,
            "cloud_database_password": cloud_database_password,
            "cloud_database_ca_path": os.getenv("CLOUD_DATABASE_CA_PATH", "").strip(),
            "database_connect_timeout": int(os.getenv("DATABASE_CONNECT_TIMEOUT", "10")),
            "database_pool_size": int(os.getenv("DATABASE_POOL_SIZE", "3")),
            "database_max_overflow": int(os.getenv("DATABASE_MAX_OVERFLOW", "2")),
            "database_pool_timeout": int(os.getenv("DATABASE_POOL_TIMEOUT", "30")),
            "database_pool_recycle": int(os.getenv("DATABASE_POOL_RECYCLE", "1800")),
            "app_database_name": os.getenv("APP_DATABASE_NAME", "cv_analyzer"),
            "model_root": os.getenv("MODEL_ROOT") or None,
            "jwt_secret_key": os.getenv("JWT_SECRET_KEY", "change-me-in-development-only"),
            "jwt_issuer": os.getenv("JWT_ISSUER", "cv-analyzer"),
            "jwt_audience": os.getenv("JWT_AUDIENCE", "cv-analyzer-api"),
            "auth_provider_mode": os.getenv("AUTH_PROVIDER_MODE", "local").strip().lower(),
            "supabase_project_ref": os.getenv("SUPABASE_PROJECT_REF", "").strip(),
            "supabase_url": os.getenv("SUPABASE_URL", "").strip().rstrip("/"),
            "supabase_issuer": os.getenv("SUPABASE_ISSUER", "").strip(),
            "supabase_jwks_url": os.getenv("SUPABASE_JWKS_URL", "").strip(),
            "supabase_jwt_audience": os.getenv("SUPABASE_JWT_AUDIENCE", "authenticated").strip(),
            "supabase_publishable_key": os.getenv("SUPABASE_PUBLISHABLE_KEY", "").strip(),
            "supabase_auth_timeout_seconds": int(os.getenv("SUPABASE_AUTH_TIMEOUT_SECONDS", "5")),
            "email_auth_enabled": os.getenv("EMAIL_AUTH_ENABLED", "false").lower() in {"1", "true", "yes", "on"},
            "auth_email_delivery": os.getenv("AUTH_EMAIL_DELIVERY", "mock").strip().lower(),
            "auth_email_from": os.getenv("AUTH_EMAIL_FROM", "no-reply@cv-analyzer.local").strip(),
            "auth_email_base_url": os.getenv("AUTH_EMAIL_BASE_URL", "http://127.0.0.1:3000").strip().rstrip("/"),
            "auth_email_token_ttl_minutes": int(os.getenv("AUTH_EMAIL_TOKEN_TTL_MINUTES", "30")),
            "auth_email_min_resend_seconds": int(os.getenv("AUTH_EMAIL_MIN_RESEND_SECONDS", "60")),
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
            "storage_backend": os.getenv("STORAGE_BACKEND", "local").strip().lower(),
            "supabase_storage_server_key": os.getenv("SUPABASE_STORAGE_SERVER_KEY", "").strip(),
            "supabase_storage_resumes_bucket": os.getenv("SUPABASE_STORAGE_RESUMES_BUCKET", "resumes").strip(),
            "supabase_storage_reports_bucket": os.getenv("SUPABASE_STORAGE_REPORTS_BUCKET", "reports").strip(),
            "supabase_storage_signed_url_ttl_seconds": int(os.getenv("SUPABASE_STORAGE_SIGNED_URL_TTL_SECONDS", "300")),
            "supabase_storage_timeout_seconds": int(os.getenv("SUPABASE_STORAGE_TIMEOUT_SECONDS", "10")),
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
