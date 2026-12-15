"""Secret-safe FastAPI startup check against the configured cloud database."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from dotenv import load_dotenv

from scripts.cloud_database_common import PROJECT_ROOT, safe_error


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--env-file", required=True)
    parser.add_argument("--output", default="reports/cloud_fastapi_verification_v1.json")
    args = parser.parse_args()
    report = {"phase": "16A-3", "operation": "fastapi_cloud_startup", "credentials_recorded": False, "cloud_mutations_performed": False, "status": "blocked"}
    try:
        env_path = Path(args.env_file).expanduser().resolve()
        if not env_path.is_file():
            raise RuntimeError("Cloud runtime environment file does not exist")
        load_dotenv(env_path, override=True)
        if os.environ.get("DATABASE_TARGET", "").lower() not in {"cloud", "supabase"}:
            raise RuntimeError("Cloud runtime environment is not selected")
        from fastapi.testclient import TestClient
        from app.main import app

        with TestClient(app) as client:
            health = client.get("/health")
            database = client.get("/health/database")
        report["checks"] = {
            "health": {"status_code": health.status_code, "passed": health.status_code == 200},
            "database_health": {"status_code": database.status_code, "passed": database.status_code == 200},
        }
        report["status"] = "passed" if health.status_code == 200 and database.status_code == 200 else "failed"
        code = 0 if report["status"] == "passed" else 1
    except Exception as error:
        report["blocker"] = safe_error(error)
        report["status"] = "failed_or_blocked"
        code = 1
    target = PROJECT_ROOT / args.output
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("FastAPI cloud startup check completed without displaying credentials.")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
