from pathlib import Path

import pytest

from scripts.phase17c_final_readiness import parse_pg_uri, production_connection_config
from scripts.phase17d_merge_rehearsal import rls_reconciliation, sanitize_dump_sql, target_config
from scripts.phase17d_migration_adapters import adapt_json, adapt_jsonb, adapt_values
from scripts.phase17d_storage_recovery import file_hash_index
from scripts.phase17d_prepare_storage_migration import _sha256
from scripts.phase17d_production_conflict_scan import (
    normalized_email,
    unique_indexes,
    users_by_email,
    verified_candidate_smoke_inventory,
)


def test_phase17d_local_uri_uses_the_phase17c_password_fallback() -> None:
    target = parse_pg_uri(
        "postgresql://app@127.0.0.1:5432/cv_analyzer",
        "synthetic-password",
    )

    assert target["user"] == "app"
    assert target["password"] == "synthetic-password"
    assert target["host"] == "127.0.0.1"


def test_phase17c_production_connection_config_enforces_project_and_tls(tmp_path: Path) -> None:
    ca_path = tmp_path / "ca.crt"
    ca_path.write_text("synthetic-ca", encoding="utf-8")
    target, configured_ca = production_connection_config(
        {
            "SUPABASE_ADMIN_DATABASE_URI": (
                "postgresql://postgres.webmgxidfqqiviconzhg:synthetic-password@"
                "db.example.invalid:5432/postgres"
            ),
            "CLOUD_DATABASE_CA_PATH": str(ca_path),
        },
        expected_project_ref="webmgxidfqqiviconzhg",
    )

    assert target["host"] == "db.example.invalid"
    assert target["sslmode"] == "verify-full"
    assert configured_ca == str(ca_path)

    with pytest.raises(RuntimeError, match="supabase_project_mismatch"):
        production_connection_config(
            {
                "SUPABASE_ADMIN_DATABASE_URI": (
                    "postgresql://postgres.other-project:synthetic-password@"
                    "db.example.invalid:5432/postgres"
                ),
                "CLOUD_DATABASE_CA_PATH": str(ca_path),
            },
            expected_project_ref="webmgxidfqqiviconzhg",
        )


def test_storage_hash_index_is_path_free(tmp_path: Path) -> None:
    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"
    first.write_bytes(b"synthetic-resume")
    second.write_bytes(b"synthetic-resume")

    pairs, file_count, total_bytes, scan_errors = file_hash_index([tmp_path])

    assert file_count == 2
    assert total_bytes == 2 * len(b"synthetic-resume")
    assert scan_errors == 0
    assert len(pairs) == 1
    assert all(not str(first) in str(pair) for pair in pairs)


def test_merge_rehearsal_strips_randomized_dump_restriction_keys() -> None:
    dump = "\\restrict randomized-key\nCREATE SCHEMA public;\n\\unrestrict randomized-key\n"

    normalized = sanitize_dump_sql(dump)

    assert normalized == "CREATE SCHEMA public;\n"


def test_merge_rehearsal_rejects_unexpected_dump_meta_commands() -> None:
    with pytest.raises(RuntimeError, match="unsupported_dump_meta_command"):
        sanitize_dump_sql("\\connect another_database\n")


def test_merge_rehearsal_requires_postgresql17_loopback_target() -> None:
    config = target_config(
        {
            "REHEARSAL_DB_HOST": "127.0.0.1",
            "REHEARSAL_DB_PORT": "5433",
            "REHEARSAL_DB_USER": "synthetic-user",
            "REHEARSAL_DB_PASSWORD": "synthetic-password",
            "REHEARSAL_DB_NAME": "postgres",
        }
    )

    assert config["host"] == "127.0.0.1"
    assert config["port"] == 5433

    with pytest.raises(RuntimeError, match="rehearsal_target_must_be_127_0_0_1_port_5433"):
        target_config(
            {
                "REHEARSAL_DB_HOST": "db.example.invalid",
                "REHEARSAL_DB_PORT": "5433",
                "REHEARSAL_DB_USER": "synthetic-user",
                "REHEARSAL_DB_PASSWORD": "synthetic-password",
                "REHEARSAL_DB_NAME": "postgres",
            }
        )


def test_phase17d_jsonb_values_use_psycopg_jsonb_adapter() -> None:
    from psycopg.types.json import Json, Jsonb

    adapted = adapt_jsonb({"synthetic": ["value"]})
    values = adapt_values(("title", "extraction_data"), ("role", {}), jsonb_columns=("extraction_data",))

    assert isinstance(adapted, Jsonb)
    assert isinstance(adapt_json({"synthetic": True}), Json)
    assert adapt_jsonb(None) is None
    assert values[0] == "role"
    assert isinstance(values[1], Jsonb)


def test_phase17d_jsonb_adapter_rejects_non_json_value() -> None:
    with pytest.raises(TypeError, match="unsupported_json_value_type"):
        adapt_jsonb(object())


def test_phase17d_rls_reconciliation_does_not_invent_policies() -> None:
    result = rls_reconciliation({"rls_enabled_tables": 2, "policies": 2})

    assert result["status"] == "blocked_snapshot_policy_manifest_missing"
    assert result["expected_cloud_enabled_tables"] == 24
    assert result["expected_cloud_policy_count"] == 23
    assert result["safe_action"] == "do_not_invent_or_enable_generic_policies"


def test_storage_plan_hashes_synthetic_file_without_recording_path(tmp_path: Path) -> None:
    path = tmp_path / "synthetic.txt"
    path.write_bytes(b"synthetic-private-file")

    digest = _sha256(path)

    assert len(digest) == 64
    assert str(path) not in digest


class _Rows:
    def __init__(self, rows):
        self._rows = rows

    def fetchall(self):
        return list(self._rows)


class _CatalogConnection:
    def __init__(self, rows):
        self.rows = rows

    def execute(self, query, params=()):
        assert "FROM pg_index" in query
        return _Rows(self.rows)


def test_conflict_scan_catalogs_standalone_partial_and_expression_unique_indexes() -> None:
    connection = _CatalogConnection(
        [
            ("users_pkey", True, False, False, "CREATE UNIQUE INDEX users_pkey", None, ["id"]),
            ("ix_users_email", False, False, False, "CREATE UNIQUE INDEX ix_users_email ON public.users USING btree (email)", None, ["email"]),
            ("ix_users_active_email", False, True, False, "CREATE UNIQUE INDEX ix_users_active_email ON public.users USING btree (email) WHERE (status = 'active')", "(status = 'active')", ["email"]),
            ("ix_users_lower_email", False, False, True, "CREATE UNIQUE INDEX ix_users_lower_email ON public.users USING btree (lower(email))", None, []),
        ]
    )

    indexes = unique_indexes(connection, "users")

    by_name = {item["name"]: item for item in indexes}
    assert set(by_name) == {"ix_users_active_email", "ix_users_email", "ix_users_lower_email"}
    assert by_name["ix_users_active_email"]["partial"] is True
    assert by_name["ix_users_lower_email"]["expression"] is True
    assert by_name["ix_users_lower_email"]["columns"] == []


def test_conflict_scan_normalizes_email_only_in_memory() -> None:
    assert normalized_email("  Candidate@Example.Invalid ") == "candidate@example.invalid"

    class UsersConnection:
        def execute(self, query, params=()):
            assert "FROM public.users" in query
            return _Rows([("user-id", " Candidate@Example.Invalid ", "candidate", "active")])

    result = users_by_email(UsersConnection())

    assert set(result) == {"candidate@example.invalid"}
    assert result["candidate@example.invalid"]["role"] == "candidate"


def test_candidate_smoke_inventory_requires_verified_explicit_identity() -> None:
    class CandidateConnection:
        def execute(self, query, params=()):
            return _Rows(
                [
                    ("candidate-one", "confirmed-subject"),
                    ("orphan-candidate", "missing-subject"),
                ]
            )

    result = verified_candidate_smoke_inventory(
        CandidateConnection(),
        [{"id": "confirmed-subject", "email_confirmed_at": "2026-12-18T00:00:00Z"}],
    )

    assert result["eligible_verified_candidate_count"] == 1
    assert result["email_only_selection"] is False
    assert result["selected_application_user_sha256"]
