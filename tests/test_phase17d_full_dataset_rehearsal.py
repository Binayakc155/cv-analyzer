from pathlib import Path

import pytest

from scripts.phase17d_full_dataset_rehearsal import load_rehearsal_configs, resolve_repo_path
from scripts.phase17c_final_readiness import parse_pg_uri
from scripts.phase17d_production_migration import connect


def write_env(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    return path


def test_source_and_rehearsal_configuration_are_isolated(tmp_path):
    source = write_env(
        tmp_path / "source.env",
        "DATABASE_URL=postgresql://source_user:source_password@127.0.0.1:5432/source_db\n"
        "REHEARSAL_DB_HOST=must-not-leak\n",
    )
    rehearsal = write_env(
        tmp_path / "rehearsal.env",
        "DATABASE_URL=postgresql://wrong-target/db\n"
        "REHEARSAL_DB_HOST=127.0.0.1\n"
        "REHEARSAL_DB_PORT=5433\n"
        "REHEARSAL_DB_USER=pg17_runner\n"
        "REHEARSAL_DB_PASSWORD=synthetic-secret\n"
        "REHEARSAL_DB_NAME=postgres\n",
    )

    source_values, rehearsal_values = load_rehearsal_configs(source, rehearsal)

    assert source_values["DATABASE_URL"].endswith("/source_db")
    assert "REHEARSAL_DB_HOST" not in source_values
    assert "DATABASE_URL" not in rehearsal_values
    assert rehearsal_values["REHEARSAL_DB_PORT"] == "5433"


def test_relative_environment_paths_are_repository_relative(tmp_path, monkeypatch):
    import scripts.phase17d_full_dataset_rehearsal as runner

    monkeypatch.setattr(runner, "ROOT", tmp_path)
    assert resolve_repo_path(Path(".env")) == (tmp_path / ".env").resolve()


def test_missing_source_database_url_is_rejected_before_database_creation(tmp_path):
    source = write_env(tmp_path / "source.env", "OTHER=value\n")
    rehearsal = write_env(
        tmp_path / "rehearsal.env",
        "REHEARSAL_DB_HOST=127.0.0.1\nREHEARSAL_DB_PORT=5433\n"
        "REHEARSAL_DB_USER=user\nREHEARSAL_DB_PASSWORD=password\nREHEARSAL_DB_NAME=postgres\n",
    )
    with pytest.raises(RuntimeError, match=r"required_configuration_missing:DATABASE_URL"):
        load_rehearsal_configs(source, rehearsal)


def test_non_loopback_or_wrong_port_rehearsal_target_is_rejected(tmp_path):
    source = write_env(tmp_path / "source.env", "DATABASE_URL=postgresql://u:p@127.0.0.1:5432/db\n")
    rehearsal = write_env(
        tmp_path / "rehearsal.env",
        "REHEARSAL_DB_HOST=remote.example\nREHEARSAL_DB_PORT=5432\n"
        "REHEARSAL_DB_USER=user\nREHEARSAL_DB_PASSWORD=password\nREHEARSAL_DB_NAME=postgres\n",
    )
    with pytest.raises(RuntimeError, match="rehearsal_database_must_be_loopback"):
        load_rehearsal_configs(source, rehearsal)


@pytest.mark.parametrize(
    ("uri", "password"),
    [
        ("postgresql://user:p%40ss%23word@127.0.0.1:5432/db", "p@ss#word"),
        ("postgresql+psycopg://user:p%40ss%3Aword@127.0.0.1:5432/db", "p@ss:word"),
        ("postgres://user:p%40ss%40word@127.0.0.1:5432/db", "p@ss@word"),
    ],
)
def test_phase17c_parser_supports_driver_prefix_and_encoded_password(uri, password):
    parsed = parse_pg_uri(uri)
    assert parsed["user"] == "user"
    assert parsed["password"] == password
    assert parsed["dbname"] == "db"


@pytest.mark.parametrize("sslmode", [None, ""])
def test_executor_omits_absent_or_empty_sslmode(monkeypatch, sslmode):
    captured = {}

    def fake_connect(**kwargs):
        captured.update(kwargs)
        return object()

    monkeypatch.setattr("scripts.phase17d_production_migration.psycopg.connect", fake_connect)
    uri = "postgresql://user:p%40ss@127.0.0.1:5432/db"
    if sslmode is not None:
        uri += "?sslmode="
    connection = connect({"DATABASE_URL": uri})
    assert connection is not None
    assert "sslmode" not in captured


def test_executor_preserves_explicit_verify_full(monkeypatch):
    captured = {}

    def fake_connect(**kwargs):
        captured.update(kwargs)
        return object()

    monkeypatch.setattr("scripts.phase17d_production_migration.psycopg.connect", fake_connect)
    connect({"DATABASE_URL": "postgresql://user:p%40ss@db.example.invalid:5432/db?sslmode=verify-full"})
    assert captured["sslmode"] == "verify-full"
