"""Read-only count of scoped runtime sessions for the Phase 17F gate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from scripts.phase17c_final_readiness import (
    PROJECT_REF,
    connect_read_only,
    load_env,
    production_connection_config,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--env-file", default=".env.cloud.admin")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    values = load_env((root / args.env_file).resolve())
    target, ca_path = production_connection_config(values, expected_project_ref=PROJECT_REF)
    connection = connect_read_only(target, ca_path)
    try:
        row = connection.execute(
            """
            select count(*)
            from pg_stat_activity
            where usename like 'cv_analyzer_app%'
              and datname = current_database()
            """
        ).fetchone()
        print(json.dumps({
            "status": "passed" if row is not None else "blocked",
            "runtime_session_count": int(row[0]) if row is not None else None,
            "credentials_printed": False,
            "production_mutations_performed": False,
        }, separators=(",", ":")))
        return 0 if row is not None else 1
    finally:
        connection.rollback()
        connection.close()


if __name__ == "__main__":
    raise SystemExit(main())
