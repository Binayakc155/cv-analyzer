import pytest

from app.config import Settings


def test_cloud_target_requires_tls() -> None:
    settings = Settings(database_target="cloud", database_url="postgresql+psycopg://runtime@db.example:5432/postgres")
    with pytest.raises(RuntimeError, match="TLS"):
        settings.validate_database_target()


def test_cloud_target_rejects_empty_url() -> None:
    settings = Settings(database_target="cloud", database_url="")
    with pytest.raises(RuntimeError, match="configured"):
        settings.validate_database_target()


def test_local_target_rejects_remote_host() -> None:
    settings = Settings(database_target="local", database_url="postgresql+psycopg://runtime@db.example:5432/cv_analyzer")
    with pytest.raises(RuntimeError, match="loopback"):
        settings.validate_database_target()


def test_test_target_rejects_remote_host() -> None:
    settings = Settings(database_target="test", database_url="postgresql+psycopg://runtime@db.example:5432/cv_analyzer_test")
    with pytest.raises(RuntimeError, match="loopback"):
        settings.validate_database_target()
