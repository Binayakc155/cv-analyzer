from pathlib import Path

import pytest

from scripts.phase17d_production_migration import (
    EXCLUDED_TABLES,
    TableSpec,
    dependency_order,
    load_env,
    merge_missing_env_values,
    storage_content_type,
    storage_metadata_columns,
    storage_endpoint_scope,
    storage_object_endpoint,
    safe_storage_response,
    storage_object_missing,
    StorageTransfer,
    QuarantinePlan,
    build_quarantine_plan,
    copy_table,
    _equivalent,
    write_quarantine_manifest,
    main,
)
from scripts.phase17d_storage_reconciliation import source_database_config
from scripts.phase17d_storage_reconciliation import _list_objects, _remote_path
from scripts.phase17d_storage_reconciliation import _storage_key, _response_details
from scripts.phase17d_production_migration import canonical_storage_key
from scripts.phase17d_migration_adapters import adapt_jsonb
from scripts.phase17c_final_readiness import connect_read_only


def test_dependency_order_parents_first():
    specs = {
        "parent": TableSpec("parent", ("id",), ("id",), frozenset(), frozenset(), frozenset()),
        "child": TableSpec("child", ("id", "parent_id"), ("id",), frozenset(), frozenset(), frozenset({"parent"})),
    }
    assert dependency_order(specs) == ["parent", "child"]


def test_production_plan_mode_is_non_mutating(tmp_path, capsys):
    source = tmp_path / "source.env"
    target = tmp_path / "target.env"
    source.write_text("DATABASE_URL=postgresql://source:password@127.0.0.1:5432/db\n", encoding="utf-8")
    target.write_text("DATABASE_URL=postgresql://target:password@127.0.0.1:5432/db\nSUPABASE_PROJECT_REF=webmgxidfqqiviconzhg\n", encoding="utf-8")
    import sys

    old = sys.argv
    sys.argv = ["migration", "--source-env", str(source), "--target-env", str(target), "--source-root", str(tmp_path), "--project-ref", "webmgxidfqqiviconzhg"]
    try:
        assert main() == 0
    finally:
        sys.argv = old
    assert "production_mutations_performed=false" in capsys.readouterr().out


def test_execute_requires_all_production_confirmations(tmp_path):
    source = tmp_path / "source.env"
    target = tmp_path / "target.env"
    source.write_text("DATABASE_URL=postgresql://source:password@127.0.0.1:5432/db\n", encoding="utf-8")
    target.write_text("DATABASE_URL=postgresql://target:password@127.0.0.1:5432/db\nSUPABASE_PROJECT_REF=webmgxidfqqiviconzhg\n", encoding="utf-8")
    import sys

    old = sys.argv
    sys.argv = ["migration", "--source-env", str(source), "--target-env", str(target), "--source-root", str(tmp_path), "--project-ref", "webmgxidfqqiviconzhg", "--execute"]
    try:
        with pytest.raises(RuntimeError, match="explicit_production_confirmations_required"):
            main()
    finally:
        sys.argv = old


def test_refresh_sessions_are_excluded():
    assert "refresh_sessions" in EXCLUDED_TABLES
    assert "email_auth_tokens" in EXCLUDED_TABLES


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ({"scope": ["synthetic"]}, {"scope": ["synthetic"]}),
        ([{"nested": True}], [{"nested": True}]),
        ({"nullable": None}, {"nullable": None}),
        ('{"scope": ["synthetic"]}', {"scope": ["synthetic"]}),
        ('[{"ok": true}]', [{"ok": True}]),
        ("not-json", "not-json"),
    ],
)
def test_jsonb_adapter_handles_native_and_serialized_values(value, expected):
    adapted = adapt_jsonb(value)
    assert adapted.obj == expected


def test_equivalent_treats_postgres_nan_values_as_equal():
    value = float("nan")
    assert _equivalent((value,), (value,))


def test_equivalent_still_rejects_real_value_difference():
    assert not _equivalent((1.0,), (2.0,))


def test_duplicate_empty_database_url_does_not_erase_valid_value(tmp_path):
    env = tmp_path / "local.env"
    env.write_text("DATABASE_URL=postgresql://user:pass@127.0.0.1:5432/db\nDATABASE_URL=\n", encoding="utf-8")
    values = load_env(env)
    assert values["DATABASE_URL"].endswith("/db")


def test_storage_reconciliation_uses_password_fallback_and_sqlalchemy_uri(tmp_path):
    env = tmp_path / ".env"
    env.write_text(
        "DATABASE_URL=postgresql+psycopg://app@127.0.0.1:5432/cv_analyzer\n"
        "POSTGRES_APP_PASSWORD=local-only-password\n",
        encoding="utf-8",
    )
    target, _ = source_database_config(env)
    assert target["user"] == "app"
    assert target["password"] == "local-only-password"
    assert target["dbname"] == "cv_analyzer"


def test_storage_reconciliation_rejects_empty_database_url_without_traceback(tmp_path):
    env = tmp_path / ".env"
    env.write_text("DATABASE_URL=\nPOSTGRES_APP_PASSWORD=local-only-password\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="required_configuration_missing:DATABASE_URL"):
        source_database_config(env)


def test_storage_reconciliation_preserves_nested_report_paths():
    assert canonical_storage_key("reports", ".data/reports/2026/monthly/report.pdf") == ".data/reports/2026/monthly/report.pdf"
    assert canonical_storage_key("resumes", r".data\resumes\candidate.pdf") == ".data/resumes/candidate.pdf"
    assert _remote_path(".data/reports/2026/monthly/report.pdf") == "reports/.data/reports/2026/monthly/report.pdf"
    assert _remote_path("reports/2026/monthly/report.pdf") == "reports/2026/monthly/report.pdf"
    assert _storage_key("reports/2026/monthly/report.pdf") == "2026/monthly/report.pdf"


def test_storage_reconciliation_separates_api_errors_from_checksum_conflicts():
    details = _response_details(400, b'{"error":"InvalidKey","message":"object path is invalid"}')
    assert details["http_status"] == 400
    assert details["supabase_error_code"] == "InvalidKey"
    assert details["supabase_error_message"] == "object path is invalid"


def test_storage_listing_recurses_folders_and_paginates(monkeypatch):
    root_page = [{"name": "2026", "id": None, "metadata": None}] + [
        {"name": f"f-{index}.pdf", "id": f"object-{index}", "metadata": {"size": 1}}
        for index in range(999)
    ]
    responses = {
        "2026/": (200, [{"name": "a.pdf", "id": "object-a", "metadata": {"size": 1}}, {"name": "nested", "id": None, "metadata": None}]),
        "2026/nested/": (200, [{"name": "b.pdf", "id": "object-b", "metadata": {"size": 1}}]),
    }

    def fake_request(base, key, method, endpoint, body=None):
        payload = __import__("json").loads(body.decode())
        prefix = payload["prefix"]
        if prefix == "":
            entries = root_page if payload["offset"] == 0 else [{"name": "final.pdf", "id": "object-final", "metadata": {"size": 1}}]
            return 200, __import__("json").dumps(entries).encode()
        status, entries = responses[prefix]
        return status, __import__("json").dumps(entries).encode()

    monkeypatch.setattr("scripts.phase17d_storage_reconciliation._request", fake_request)
    result = _list_objects("https://example/storage/v1", "fictional")
    assert "reports/2026/a.pdf" in result
    assert "reports/2026/nested/b.pdf" in result
    assert "reports/final.pdf" in result
    assert len(result) == 1002


def test_supplemental_runtime_values_fill_only_missing_target_values():
    target = {"DATABASE_URL": "postgresql://admin:secret@example/db", "SUPABASE_URL": ""}
    supplemental = {
        "DATABASE_URL": "postgresql://runtime:secret@example/db",
        "SUPABASE_URL": "https://example.supabase.co",
        "SUPABASE_STORAGE_SERVER_KEY": "fictional-storage-key",
    }
    merged = merge_missing_env_values(target, supplemental)
    assert merged["DATABASE_URL"].startswith("postgresql://admin:")
    assert merged["SUPABASE_URL"] == "https://example.supabase.co"
    assert merged["SUPABASE_STORAGE_SERVER_KEY"] == "fictional-storage-key"


def test_storage_projection_supports_production_schema_without_mime_type():
    assert storage_metadata_columns(("id", "storage_uri", "content_sha256", "file_size_bytes")) == (
        "storage_uri", "content_sha256", "file_size_bytes"
    )
    assert storage_content_type("candidate/resume.pdf") == "application/pdf"
    assert storage_endpoint_scope("/object/resumes/private/path.pdf") == "/object/<bucket>"
    assert storage_object_endpoint("resumes", "candidate folder/cv résumé.pdf") == "/object/resumes/candidate%20folder/cv%20r%C3%A9sum%C3%A9.pdf"


def test_read_only_helper_starts_explicit_read_only_transaction(monkeypatch):
    class Cursor:
        def fetchone(self):
            return ("on",)

    class Connection:
        def __init__(self):
            self.calls = []
            self.commits = 0
            self.closed = False

        def execute(self, statement):
            self.calls.append(statement)
            return Cursor()

        def commit(self):
            self.commits += 1

        def rollback(self):
            self.calls.append("ROLLBACK")

        def close(self):
            self.closed = True

    connection = Connection()
    monkeypatch.setattr("scripts.phase17c_final_readiness.psycopg.connect", lambda **kwargs: connection)
    result = connect_read_only({"host": "127.0.0.1", "port": 5432, "user": "u", "password": "p", "dbname": "db"})
    assert result is connection
    assert connection.commits == 1
    assert "BEGIN READ ONLY" in connection.calls
    assert "SHOW transaction_read_only" in connection.calls


def test_storage_response_keeps_http_error_code_without_secrets():
    detail = safe_storage_response(400, b'{"statusCode":"400","error":"InvalidKey","message":"bad object path"}')
    assert detail.startswith("http_400:")
    assert "InvalidKey" in detail
    assert "bad object path" in detail


def test_storage_missing_classifier_accepts_supabase_no_such_key_shape():
    body = b'{"statusCode":"404","error":"not_found","code":"NoSuchKey","message":"Object not found"}'
    assert storage_object_missing(400, body) is True
    assert storage_object_missing(400, b'{"error":"InvalidKey"}') is False
    assert storage_object_missing(404, b"") is True


def test_storage_existing_probe_does_not_upload_on_non_missing_error(tmp_path):
    candidate = tmp_path / "report.json"
    candidate.write_bytes(b"synthetic")
    transfer = StorageTransfer(
        {"SUPABASE_URL": "https://example.supabase.co", "SUPABASE_STORAGE_SERVER_KEY": "fictional"},
        tmp_path,
    )
    transfer.request = lambda method, endpoint, body=None, content_type=None: (400, b'{"error":"InvalidKey"}')
    with pytest.raises(RuntimeError, match="storage_existing_object_probe_failed:http_400"):
        transfer.upload_if_available("reports", "report.json", None, 9, "application/json")
    assert transfer.created == []


def test_storage_upload_tracks_before_verification_for_rollback(tmp_path):
    candidate = tmp_path / "report.json"
    candidate.write_bytes(b"synthetic")
    transfer = StorageTransfer(
        {"SUPABASE_URL": "https://example.supabase.co", "SUPABASE_STORAGE_SERVER_KEY": "fictional"},
        tmp_path,
    )
    calls = iter([(404, b""), (201, b""), (500, b'{"message":"verification failed"}')])
    transfer.request = lambda method, endpoint, body=None, content_type=None: next(calls)
    with pytest.raises(RuntimeError, match="storage_upload_checksum_failed:http_500"):
        transfer.upload_if_available("reports", "report.json", None, 9, "application/json")
    assert transfer.created == [("reports", "report.json")]


def test_storage_upload_normalizes_legacy_windows_path_for_remote_key(tmp_path):
    folder = tmp_path / "legacy"
    folder.mkdir()
    candidate = folder / "report.json"
    candidate.write_bytes(b"synthetic")
    transfer = StorageTransfer(
        {"SUPABASE_URL": "https://example.supabase.co", "SUPABASE_STORAGE_SERVER_KEY": "fictional"},
        tmp_path,
    )
    calls = iter([(404, b""), (201, b""), (200, b"synthetic")])
    endpoints = []

    def fake_request(method, endpoint, body=None, content_type=None):
        endpoints.append(endpoint)
        return next(calls)

    transfer.request = fake_request
    assert transfer.upload_if_available("reports", r"legacy\report.json", None, 9, "application/json") == "uploaded_verified"
    assert endpoints == [
        "/object/reports/legacy/report.json",
        "/object/reports/legacy/report.json",
        "/object/reports/legacy/report.json",
    ]


class _Rows:
    def __init__(self, rows):
        self.rows = rows

    def fetchall(self):
        return list(self.rows)

    def fetchone(self):
        return self.rows[0] if self.rows else None


class _ConflictCatalog:
    def __init__(self, users, profiles=()):
        self.users = users
        self.profiles = profiles
        self.writes = []

    def execute(self, statement, params=None):
        text = str(statement)
        if "users" in text:
            return _Rows(self.users)
        if "profiles" in text:
            return _Rows(self.profiles)
        self.writes.append((text, params))
        return _Rows([])


def test_quarantine_plan_propagates_from_conflicting_user_to_dependents():
    specs = {
        "users": TableSpec("users", ("id", "email"), ("id",), frozenset(), frozenset(), frozenset()),
        "profiles": TableSpec(
            "profiles",
            ("id", "user_id"),
            ("id",),
            frozenset(),
            frozenset(),
            frozenset({"users"}),
            ((("user_id",), "users", ("id",)),),
        ),
    }
    source = _ConflictCatalog([("source-user", "same@example.invalid")], [("profile", "source-user")])
    target = _ConflictCatalog([("destination-user", "same@example.invalid")])
    plan = build_quarantine_plan(source, target, specs, ["users", "profiles"], approved=True)
    assert plan.source_user_ids == frozenset({"source-user"})
    assert plan.record_counts == {"profiles": 1, "users": 1}
    assert plan.is_blocked("profiles", ("profile",))


def test_quarantine_plan_requires_explicit_approval_for_destination_conflict():
    specs = {"users": TableSpec("users", ("id", "email"), ("id",), frozenset(), frozenset(), frozenset())}
    source = _ConflictCatalog([("source-user", "same@example.invalid")])
    target = _ConflictCatalog([("destination-user", "same@example.invalid")])
    with pytest.raises(RuntimeError, match="approved_identity_quarantine_required"):
        build_quarantine_plan(source, target, specs, ["users"], approved=False)


def test_quarantine_plan_does_not_requarantine_same_uuid_on_idempotent_pass():
    specs = {"users": TableSpec("users", ("id", "email"), ("id",), frozenset(), frozenset(), frozenset())}
    source = _ConflictCatalog([("same-user", "same@example.invalid")])
    target = _ConflictCatalog([("same-user", "same@example.invalid")])
    plan = build_quarantine_plan(source, target, specs, ["users"], approved=False)
    assert plan.source_user_ids == frozenset()
    assert plan.record_counts == {}


def test_copy_table_skips_quarantined_primary_key_without_writing():
    spec = TableSpec("users", ("id", "email"), ("id",), frozenset(), frozenset(), frozenset())
    source = _ConflictCatalog([("source-user", "same@example.invalid")])
    target = _ConflictCatalog([])
    plan = QuarantinePlan({"users": frozenset({("source-user",)})}, frozenset({"source-user"}), 1)
    assert copy_table(source, target, spec, plan) == 0
    assert target.writes == []


def test_quarantine_manifest_is_sanitized_and_ignored(tmp_path):
    plan = QuarantinePlan(
        {"users": frozenset({("source-user",)}), "profiles": frozenset({("profile",)})},
        frozenset({"source-user"}),
        1,
    )
    path = write_quarantine_manifest(plan, tmp_path)
    payload = __import__("json").loads(path.read_text(encoding="utf-8"))
    assert payload["email_linking_used"] is False
    assert payload["blocked_record_counts"] == {"profiles": 1, "users": 1}
    assert "same@example.invalid" not in path.read_text(encoding="utf-8")
