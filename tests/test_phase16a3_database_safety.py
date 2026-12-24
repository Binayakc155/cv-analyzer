from app.config import Settings
from app.database.connection import build_engine
from scripts.interactive_cloud_setup import (
    ADMIN_PASSWORD_ENV,
    EmptyPassword,
    SetupCancelled,
    _failure_category,
    _prompt_admin_password,
    _read_admin_uri_file,
    _validate_ca_file,
    _write_runtime_file,
)


def test_cloud_target_requires_verify_full_ca_and_runtime_secret(tmp_path) -> None:
    ca_file = tmp_path / "supabase-ca.cer"
    ca_file.write_text("fictional test certificate path", encoding="utf-8")
    configured = Settings(
        database_target="cloud",
        cloud_database_host="db.example.invalid",
        cloud_database_user="cv_analyzer_app",
        cloud_database_password="fictional-secret",
        cloud_database_ca_path=str(ca_file),
    )
    configured.validate_database_target()


def test_cloud_target_rejects_missing_ca(tmp_path) -> None:
    configured = Settings(
        database_target="cloud",
        database_url="postgresql+psycopg://cv_analyzer_app@db.example.invalid:5432/postgres?sslmode=verify-full",
        cloud_database_password="fictional-secret",
    )
    try:
        configured.validate_database_target()
    except RuntimeError as error:
        assert "CA" in str(error)
    else:  # pragma: no cover - assertion documents the fail-closed boundary
        raise AssertionError("cloud configuration without a trusted CA must be rejected")


def test_cloud_target_does_not_fall_back_to_loopback() -> None:
    configured = Settings(
        database_target="cloud",
        database_url="postgresql+psycopg://cv_analyzer_app@localhost:5432/cv_analyzer",
        cloud_database_password="fictional-secret",
    )
    try:
        configured.validate_database_target()
    except RuntimeError as error:
        assert "loopback" in str(error)
    else:  # pragma: no cover
        raise AssertionError("cloud mode must not use the local database")


def test_connection_url_does_not_retain_password() -> None:
    engine = build_engine(Settings(database_target="local", database_url="postgresql+psycopg://user:secret@localhost:5432/cv_analyzer"))
    assert engine is not None
    assert engine.url.password is None
    assert "secret" not in str(engine.url)
    engine.dispose()


def test_plain_postgresql_uri_selects_installed_psycopg3_driver(tmp_path) -> None:
    ca_file = tmp_path / "supabase-ca.crt"
    ca_file.write_text("fictional test certificate path", encoding="utf-8")
    engine = build_engine(
        Settings(
            database_target="cloud",
            database_url=(
                "postgresql://cv_analyzer_app:secret@db.example.invalid:5432/postgres"
                f"?sslmode=verify-full&sslrootcert={ca_file}"
            ),
            cloud_database_password="fictional-secret",
            cloud_database_ca_path=str(ca_file),
        )
    )
    assert engine is not None
    assert engine.url.drivername == "postgresql+psycopg"
    assert engine.url.password is None
    assert "secret" not in str(engine.url)
    assert "sslmode" not in engine.url.query
    assert "sslrootcert" not in engine.url.query
    engine.dispose()


def test_cloud_uri_password_precedes_local_password_environment(monkeypatch) -> None:
    monkeypatch.setenv("POSTGRES_APP_PASSWORD", "fictional-local-password")
    configured = Settings(
        database_target="cloud",
        database_url="postgresql://cv_analyzer_app:fictional-cloud-password@db.example.invalid:5432/postgres?sslmode=verify-full",
        cloud_database_password="",
    )
    assert configured.runtime_database_password() == "fictional-cloud-password"


def test_incomplete_certificate_download_is_rejected(tmp_path) -> None:
    partial = tmp_path / "download.crdownload"
    partial.write_bytes(b"not-a-complete-certificate" * 100)
    try:
        _validate_ca_file(partial)
    except RuntimeError as error:
        assert "extension" in str(error)
    else:  # pragma: no cover
        raise AssertionError("incomplete browser downloads must not be accepted as CA files")


def test_password_failure_categories_do_not_include_secret_values() -> None:
    assert _failure_category(SetupCancelled()) == "user_cancelled"
    assert _failure_category(EmptyPassword()) == "empty_password"


def test_process_scoped_password_is_consumed_and_removed(monkeypatch) -> None:
    monkeypatch.setenv(ADMIN_PASSWORD_ENV, "fictional-admin-secret")
    assert _prompt_admin_password() == "fictional-admin-secret"
    assert ADMIN_PASSWORD_ENV not in __import__("os").environ


def test_admin_uri_file_is_parsed_without_requiring_command_line_secret(tmp_path) -> None:
    uri_file = tmp_path / ".env.cloud.admin"
    uri_file.write_text(
        "SUPABASE_ADMIN_DATABASE_URI=postgresql://postgres.webmgxidfqqiviconzhg:fictional%40secret@aws-1-ap-northeast-1.pooler.supabase.com:5432/postgres\n",
        encoding="utf-8",
    )
    username, password, database = _read_admin_uri_file(uri_file)
    assert username == "postgres.webmgxidfqqiviconzhg"
    assert password == "fictional@secret"
    assert database == "postgres"


def test_admin_uri_file_accepts_raw_reserved_password_characters(tmp_path) -> None:
    uri_file = tmp_path / ".env.cloud.admin"
    uri_file.write_text(
        "SUPABASE_ADMIN_DATABASE_URI=postgresql://postgres.webmgxidfqqiviconzhg:fictional@#!secret@aws-1-ap-northeast-1.pooler.supabase.com:5432/postgres\n",
        encoding="utf-8",
    )
    username, password, database = _read_admin_uri_file(uri_file)
    assert username == "postgres.webmgxidfqqiviconzhg"
    assert password == "fictional@#!secret"
    assert database == "postgres"


def test_admin_uri_file_rejects_unapproved_target(tmp_path) -> None:
    uri_file = tmp_path / ".env.cloud.admin"
    uri_file.write_text(
        "SUPABASE_ADMIN_DATABASE_URI=postgresql://user:fictional-secret@db.example.invalid:5432/postgres\n",
        encoding="utf-8",
    )
    try:
        _read_admin_uri_file(uri_file)
    except RuntimeError as error:
        assert "configured Supabase session pooler" in str(error)
    else:  # pragma: no cover
        raise AssertionError("administrator URI must be restricted to the approved Supabase target")


def test_runtime_file_uses_supavisor_project_scoped_custom_role(tmp_path, monkeypatch) -> None:
    runtime_file = tmp_path / ".env.cloud.runtime"
    ca_file = tmp_path / "supabase-ca.crt"
    monkeypatch.setattr("scripts.interactive_cloud_setup._restrict_file", lambda _path: None)
    _write_runtime_file(runtime_file, host="pooler.example", password="fictional-runtime-secret", ca_path=ca_file)
    contents = runtime_file.read_text(encoding="utf-8")
    assert "CLOUD_DATABASE_USER=cv_analyzer_app.webmgxidfqqiviconzhg" in contents
    assert "CLOUD_DATABASE_PASSWORD=fictional-runtime-secret" in contents
