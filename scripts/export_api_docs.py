"""Export the FastAPI OpenAPI contract and a frontend-oriented endpoint inventory."""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.main import app  # noqa: E402


def role_hint(path: str, method: str) -> list[str]:
    if path in {"/health", "/health/database", "/openapi.json", "/docs", "/redoc"}:
        return ["public"]
    if path.endswith("/register") or path.endswith("/login") or path.endswith("/refresh") or path.endswith("/logout"):
        return ["public"]
    if path.startswith("/api/v1/dashboard/candidate") or "/resumes" in path and "recommendations" in path:
        return ["candidate"]
    if "rankings" in path or path.endswith("/applications") and "/jobs/" in path:
        return ["employer"]
    if path.startswith("/api/v1/jobs"):
        if method == "get":
            return ["candidate", "employer"]
        return ["employer"]
    if path.startswith("/api/v1/dashboard/employer"):
        return ["employer"]
    if path.startswith("/api/v1/dashboard/admin") or path.startswith("/api/v1/admin"):
        return ["administrator"]
    if path.startswith("/api/v1/reports"):
        return ["candidate", "employer", "administrator"]
    return ["authenticated"]


def main() -> None:
    schema = app.openapi()
    docs_path = ROOT / "docs/openapi.json"
    docs_path.parent.mkdir(parents=True, exist_ok=True)
    docs_path.write_text(json.dumps(schema, indent=2), encoding="utf-8")
    grouped = defaultdict(list)
    endpoint_count = 0
    for path, operations in schema["paths"].items():
        for method, operation in operations.items():
            if method.startswith("x-"):
                continue
            endpoint_count += 1
            grouped[(operation.get("tags") or ["ungrouped"])[0]].append({"method": method.upper(), "path": path, "operation_id": operation.get("operationId"), "summary": operation.get("summary"), "roles": role_hint(path, method), "security": operation.get("security", []), "parameters": operation.get("parameters", []), "request_body": operation.get("requestBody"), "responses": sorted(operation.get("responses", {}))})
    inventory = {"schema_version": "1.0", "api_title": schema["info"]["title"], "api_version": schema["info"]["version"], "base_url": "/", "endpoint_count": endpoint_count, "groups": {tag: sorted(items, key=lambda item: (item["path"], item["method"])) for tag, items in sorted(grouped.items())}, "notes": ["Role hints are implementation documentation; the OpenAPI security scheme and backend authorization dependencies are authoritative.", "Heavy model endpoints are synchronous local prototype operations and require queue/worker deployment for production scale."]}
    (ROOT / "API_ENDPOINTS.json").write_text(json.dumps(inventory, indent=2), encoding="utf-8")
    print(json.dumps({"endpoint_count": endpoint_count, "path_count": len(schema["paths"]), "openapi": str(docs_path), "inventory": str(ROOT / "API_ENDPOINTS.json")}, indent=2))


if __name__ == "__main__":
    main()
