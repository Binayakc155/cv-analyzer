import json
from pathlib import Path

import pytest

from scripts.phase17d_security_rehearsal import (
    ReplayOperationError,
    connect_maintenance,
    maintenance_database,
    manifest_catalog,
    replay_operation,
    role_or_public,
    safe_error,
)


def test_security_manifest_requires_exact_catalog() -> None:
    with pytest.raises(RuntimeError, match="security_manifest_not_catalog_verified"):
        manifest_catalog({"status": "blocked", "projects": {}})


def test_security_manifest_prefers_isolated_rehearsal_catalog() -> None:
    source, catalog = manifest_catalog(
        {
            "status": "catalog_verified",
            "projects": {
                "production": {"project_ref": "webmgxidfqqiviconzhg", "table_rls": [], "policies": []},
                "rehearsal": {"project_ref": "klwxduuedqjeuiilorgm", "table_rls": ["exact"], "policies": ["exact"]},
            },
        }
    )

    assert source == "rehearsal"
    assert catalog["project_ref"] == "klwxduuedqjeuiilorgm"


def test_security_manifest_rejects_unknown_role() -> None:
    with pytest.raises(RuntimeError, match="unknown_security_role"):
        role_or_public("untrusted_role")


def test_security_manifest_allows_catalog_managed_replay_roles() -> None:
    assert role_or_public("supabase_admin") is not None
    assert role_or_public("pg_database_owner") is not None


def test_security_replay_uses_existing_non_disposable_maintenance_database() -> None:
    assert maintenance_database({"REHEARSAL_DB_NAME": "cv_analyzer"}) == "cv_analyzer"
    with pytest.raises(RuntimeError, match="must_not_be_disposable"):
        maintenance_database({"REHEARSAL_DB_NAME": "p17d_security_20261217000000"})


def test_maintenance_connection_initializes_autocommit_before_queries(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, object] = {}

    def fake_connect(**kwargs: object) -> object:
        seen.update(kwargs)
        return object()

    monkeypatch.setattr("scripts.phase17d_security_rehearsal.psycopg.connect", fake_connect)

    connect_maintenance(
        {
            "host": "127.0.0.1",
            "port": 5433,
            "user": "rehearsal_admin",
            "password": "synthetic-only",
            "maintenance_db": "cv_analyzer",
        }
    )

    assert seen["autocommit"] is True
    assert seen["dbname"] == "cv_analyzer"


def test_security_replay_does_not_switch_autocommit_after_connect() -> None:
    source = Path("scripts/phase17d_security_rehearsal.py").read_text(encoding="utf-8")
    assert "admin.autocommit = True" not in source
    assert "connection.autocommit = True" not in source


def test_security_replay_error_preserves_operation_context() -> None:
    def fail() -> None:
        raise ValueError("synthetic postgres failure")

    with pytest.raises(ReplayOperationError) as caught:
        replay_operation("replay_default_privileges", "ALTER DEFAULT PRIVILEGES", fail)

    result = safe_error(caught.value)
    assert result["stage"] == "replay_default_privileges"
    assert result["statement_type"] == "ALTER DEFAULT PRIVILEGES"
    assert result["message"] == "synthetic postgres failure"


def test_versioned_manifest_has_no_credentials_or_rows() -> None:
    path = Path("evaluation/cloud_migration/security_manifest_20261211_11.json")
    manifest = json.loads(path.read_text(encoding="utf-8"))

    assert manifest["projects"]["production"]["project_ref"] == "webmgxidfqqiviconzhg"
    assert manifest["projects"]["rehearsal"]["project_ref"] == "klwxduuedqjeuiilorgm"
    assert manifest["credentials_or_rows_recorded"] is False
    assert manifest["projects"]["production"]["private_values_recorded"] is False
    assert manifest["projects"]["production"]["application_rows_selected"] is False
    assert manifest["projects"]["rehearsal"]["private_values_recorded"] is False
    assert manifest["projects"]["rehearsal"]["application_rows_selected"] is False
    rehearsal = manifest["projects"]["rehearsal"]
    assert rehearsal["summary"]["public_table_count"] == 24
    assert rehearsal["summary"]["rls_enabled_table_count"] == 24
    assert rehearsal["summary"]["policy_count"] == 23
    assert rehearsal["summary"]["unauthorized_service_role_table_grants"] == 0
