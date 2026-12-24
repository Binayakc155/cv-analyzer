"""Validate the Phase 17D migration package without contacting production."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "phase17d_package_validation_v1.json"
MIGRATION_SQL = ROOT / "evaluation" / "cloud_migration" / "phase17b0_email_auth_tokens_reconciliation.sql"
EXECUTOR = ROOT / "scripts" / "phase17d_execute_production.ps1"
ROLLBACK = ROOT / "scripts" / "phase17d_rollback_production.ps1"
ACTIVATION = ROOT / "PHASE17D_ACCOUNT_ACTIVATION.md"
CONFLICT_SCAN = ROOT / "scripts" / "phase17d_production_conflict_scan.py"
STORAGE_RECOVERY = ROOT / "scripts" / "phase17d_storage_recovery.py"
KEY_PREFLIGHT = ROOT / "scripts" / "phase17d_key_rotation_preflight.py"
MERGE_REHEARSAL = ROOT / "scripts" / "phase17d_merge_rehearsal.py"
JSONB_ADAPTER = ROOT / "scripts" / "phase17d_migration_adapters.py"
SECURITY_MANIFEST = ROOT / "evaluation" / "cloud_migration" / "security_manifest_20261211_11.json"
SECURITY_EXTRACTOR = ROOT / "scripts" / "phase17d_security_manifest.py"
SECURITY_REHEARSAL = ROOT / "scripts" / "phase17d_security_rehearsal.py"


def validate() -> dict:
    sql = MIGRATION_SQL.read_text(encoding="utf-8").lower()
    checks = {
        "migration_file_present": MIGRATION_SQL.is_file(),
        "creates_email_auth_tokens": "create table public.email_auth_tokens" in sql,
        "enables_rls": "enable row level security" in sql,
        "revokes_public_access": "revoke all privileges on table public.email_auth_tokens from public" in sql,
        "revokes_anon_authenticated_access": "from anon" in sql and "from authenticated" in sql,
        "backend_grant_is_scoped": "to cv_analyzer_app" in sql,
        "preserves_existing_public_schema": "drop schema public" not in sql,
        "does_not_touch_managed_auth": "auth.users" not in sql,
        "does_not_create_auth_users": "insert into auth" not in sql,
        "executor_is_guarded": EXECUTOR.is_file() and "ApproveProductionExecution" in EXECUTOR.read_text(encoding="utf-8"),
        "executor_quarantine_is_explicitly_guarded": EXECUTOR.is_file()
        and "ConfirmQuarantineDisposition" in EXECUTOR.read_text(encoding="utf-8")
        and "--approve-quarantine" in EXECUTOR.read_text(encoding="utf-8"),
        "rollback_is_guarded": ROLLBACK.is_file() and "ApproveRollback" in ROLLBACK.read_text(encoding="utf-8"),
        "activation_procedure_present": ACTIVATION.is_file() and "automatic" in ACTIVATION.read_text(encoding="utf-8").lower(),
        "conflict_scan_reuses_phase17c_helpers": CONFLICT_SCAN.is_file()
        and "production_connection_config" in CONFLICT_SCAN.read_text(encoding="utf-8")
        and "connect_read_only" in CONFLICT_SCAN.read_text(encoding="utf-8"),
        "storage_recovery_is_read_only": STORAGE_RECOVERY.is_file()
        and "does not copy, upload, delete" in STORAGE_RECOVERY.read_text(encoding="utf-8"),
        "key_rotation_preflight_is_non_mutating": KEY_PREFLIGHT.is_file()
        and "def auth_admin_probe" in KEY_PREFLIGHT.read_text(encoding="utf-8")
        and 'method="GET"' in KEY_PREFLIGHT.read_text(encoding="utf-8")
        and "/auth/v1/admin/users" in KEY_PREFLIGHT.read_text(encoding="utf-8"),
        "merge_rehearsal_is_disposable_and_synthetic": MERGE_REHEARSAL.is_file()
        and "production_mutations_performed" in MERGE_REHEARSAL.read_text(encoding="utf-8")
        and "p17d_merge_" in MERGE_REHEARSAL.read_text(encoding="utf-8")
        and "synthetic" in MERGE_REHEARSAL.read_text(encoding="utf-8").lower(),
        "shared_jsonb_adapter_present": JSONB_ADAPTER.is_file()
        and "Jsonb" in JSONB_ADAPTER.read_text(encoding="utf-8")
        and "def adapt_jsonb" in JSONB_ADAPTER.read_text(encoding="utf-8"),
        "merge_rehearsal_uses_shared_jsonb_adapter": MERGE_REHEARSAL.is_file()
        and "from scripts.phase17d_migration_adapters import adapt_values" in MERGE_REHEARSAL.read_text(encoding="utf-8"),
        "production_wrapper_declares_shared_jsonb_adapter": EXECUTOR.is_file()
        and "phase17d_migration_adapters.adapt_jsonb" in EXECUTOR.read_text(encoding="utf-8"),
        "production_wrapper_declares_security_manifest": EXECUTOR.is_file()
        and "security_manifest_20261211_11.json" in EXECUTOR.read_text(encoding="utf-8"),
        "security_manifest_present": SECURITY_MANIFEST.is_file()
        and SECURITY_MANIFEST.read_text(encoding="utf-8").find('"public_table_count": 24') >= 0
        and SECURITY_MANIFEST.read_text(encoding="utf-8").find('"rls_enabled_table_count": 24') >= 0
        and SECURITY_MANIFEST.read_text(encoding="utf-8").find('"policy_count": 23') >= 0,
        "security_manifest_distinguishes_projects": SECURITY_MANIFEST.is_file()
        and '"webmgxidfqqiviconzhg"' in SECURITY_MANIFEST.read_text(encoding="utf-8")
        and '"klwxduuedqjeuiilorgm"' in SECURITY_MANIFEST.read_text(encoding="utf-8"),
        "security_catalog_extractor_is_read_only": SECURITY_EXTRACTOR.is_file()
        and "connect_read_only" in SECURITY_EXTRACTOR.read_text(encoding="utf-8")
        and '"application_rows_selected": False' in SECURITY_EXTRACTOR.read_text(encoding="utf-8"),
        "security_rehearsal_is_disposable": SECURITY_REHEARSAL.is_file()
        and "p17d_security_" in SECURITY_REHEARSAL.read_text(encoding="utf-8")
        and "DROP DATABASE" in SECURITY_REHEARSAL.read_text(encoding="utf-8")
        and "production_mutations_performed" in SECURITY_REHEARSAL.read_text(encoding="utf-8"),
        "security_rehearsal_fails_closed": SECURITY_REHEARSAL.is_file()
        and "security_manifest_not_catalog_verified" in SECURITY_REHEARSAL.read_text(encoding="utf-8")
        and "unknown_security_role" in SECURITY_REHEARSAL.read_text(encoding="utf-8")
        and "do_not_invent" not in SECURITY_REHEARSAL.read_text(encoding="utf-8"),
    }
    return {
        "phase": "17D",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "passed" if all(checks.values()) else "blocked",
        "production_mutations_performed": False,
        "checks": checks,
        "credentials_or_private_rows_recorded": False,
        "scope": "offline package validation only; no database or Supabase API connection",
    }


def main() -> int:
    result = validate()
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"phase17d_package_status={result['status']}")
    print(f"report={REPORT}")
    print("production_mutations_performed=false")
    return 0 if result["status"] == "passed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
