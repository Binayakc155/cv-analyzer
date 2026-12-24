"""Read-only production Storage bucket probe for Phase 17D diagnostics."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from scripts.phase17d_production_migration import load_env, merge_missing_env_values, required


def safe_error(error: BaseException) -> str:
    message = re.sub(r"(?i)(password|passwd|pwd|token|apikey|authorization)=?[^\s&]+", "[redacted]", str(error))
    message = re.sub(r"https?://[^\s]+", "[redacted-url]", message)
    return message[:240]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-env", type=Path, default=Path(".env.cloud.admin"))
    parser.add_argument("--supplemental-env", type=Path, default=Path(".env.cloud.runtime"))
    args = parser.parse_args()
    target = load_env(args.target_env)
    target = merge_missing_env_values(target, load_env(args.supplemental_env))
    base = required(target, "SUPABASE_URL").rstrip("/") + "/storage/v1"
    key = required(target, "SUPABASE_STORAGE_SERVER_KEY")
    results = []
    for bucket in ("resumes", "reports"):
        request = Request(
            f"{base}/bucket/{bucket}",
            headers={"apikey": key, "Authorization": f"Bearer {key}"},
            method="GET",
        )
        try:
            with urlopen(request, timeout=15) as response:
                results.append({"bucket": bucket, "status": response.status, "result": "passed"})
        except HTTPError as error:
            results.append({"bucket": bucket, "http_status": error.code, "result": "http_error"})
        except Exception as error:
            results.append({"bucket": bucket, "exception_type": type(error).__name__, "safe_error": safe_error(error), "result": "transport_error"})
    passed = all(item["result"] == "passed" or item.get("http_status") == 200 for item in results)
    print(json.dumps({"status": "passed" if passed else "blocked", "checks": results, "production_mutations_performed": False, "credentials_printed": False}, separators=(",", ":")))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
