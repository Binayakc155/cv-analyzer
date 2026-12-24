"""Read-only guard for the known orphan Supabase identity mapping."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import text

from app.config import get_settings
from app.database.connection import build_engine

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORT = PROJECT_ROOT / "reports" / "phase17d_orphan_quarantine_v1.json"


def main() -> int:
    report: dict[str, Any] = {
        "phase": "17D-orphan-identity-quarantine",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "blocked_quarantine_pending_ownership_verification",
        "production_mutations_performed": False,
        "email_only_linking_used": False,
        "deletion_or_merge_performed": False,
        "policy": "Keep the existing mapping and dependent candidate data unchanged; reject login for the orphan subject until an explicit provider-subject ownership decision is recorded.",
    }
    try:
        settings = get_settings()
        if settings.database_target.strip().lower() not in {"local", "test"}:
            raise RuntimeError("orphan_quarantine_requires_local_or_test_database")
        engine = build_engine(settings)
        with engine.connect() as connection:
            count = connection.execute(text("SELECT count(*) FROM public.supabase_identity_links WHERE provider='supabase'")) .scalar_one()
            report["local_identity_link_count"] = int(count)
    except Exception as exc:
        report["error"] = {"exception_type": type(exc).__name__, "category": "quarantine_check_failed"}
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"phase17d_orphan_quarantine_status={report['status']}")
    print(f"report={REPORT}")
    print("production_mutations_performed=false")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
