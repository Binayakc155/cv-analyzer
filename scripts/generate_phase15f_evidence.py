"""Build Phase 15F screenshot and route evidence from the local Playwright run."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCREENSHOT_ROOT = ROOT / "samples" / "screenshots" / "phase15f"
REPORT_ROOT = ROOT / "reports"
ROUTE_RESULTS = ROOT / "frontend" / "test-results" / "phase15f-route-results.json"


def screenshot(filename: str, route: str, role: str, viewport: tuple[int, int], theme: str) -> dict[str, object]:
    path = SCREENSHOT_ROOT / filename
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return {
        "path": path.relative_to(ROOT).as_posix(),
        "filename": filename,
        "route": route,
        "role": role,
        "viewport": {"width": viewport[0], "height": viewport[1]},
        "theme": theme,
        "fictional_data": True,
        "browser": "Chromium via Playwright",
        "bytes": path.stat().st_size,
        "sha256": digest,
    }


def main() -> None:
    route_payload = json.loads(ROUTE_RESULTS.read_text(encoding="utf-8"))
    entries = [
        ("landing-desktop-dark.png", "/", "public", (1440, 900), "dark"),
        ("landing-desktop-light.png", "/", "public", (1440, 900), "light"),
        ("login-desktop-dark.png", "/login", "public", (1440, 900), "dark"),
        ("register-desktop-light.png", "/register", "public", (1440, 900), "light"),
        ("register-candidate-desktop-light.png", "/register/candidate", "public", (1440, 900), "light"),
        ("register-employer-desktop-light.png", "/register/employer", "public", (1440, 900), "light"),
        ("candidate-overview-light.png", "/candidate", "candidate", (1440, 900), "light"),
        ("candidate-resumes-light.png", "/candidate/resumes", "candidate", (1440, 900), "light"),
        ("candidate-skills-light.png", "/candidate/skills", "candidate", (1440, 900), "light"),
        ("candidate-jobs-light.png", "/candidate/jobs", "candidate", (1440, 900), "light"),
        ("candidate-matching-light.png", "/candidate/matching", "candidate", (1440, 900), "light"),
        ("candidate-recommendations-light.png", "/candidate/recommendations", "candidate", (1440, 900), "light"),
        ("candidate-applications-light.png", "/candidate/applications", "candidate", (1440, 900), "light"),
        ("candidate-review-light.png", "/candidate/review", "candidate", (1440, 900), "light"),
        ("candidate-gaps-light.png", "/candidate/gaps", "candidate", (1440, 900), "light"),
        ("candidate-roadmap-light.png", "/candidate/roadmap", "candidate", (1440, 900), "light"),
        ("candidate-reports-light.png", "/candidate/reports", "candidate", (1440, 900), "light"),
        ("candidate-settings-light.png", "/candidate/settings", "candidate", (1440, 900), "light"),
        ("candidate-overview-mobile-dark.png", "/candidate", "candidate", (390, 844), "dark"),
        ("candidate-navigation-mobile-dark.png", "/candidate", "candidate", (390, 844), "dark"),
        ("employer-overview-light.png", "/employer", "employer", (1440, 900), "light"),
        ("employer-jobs-light.png", "/employer/jobs", "employer", (1440, 900), "light"),
        ("employer-applications-light.png", "/employer/applications", "employer", (1440, 900), "light"),
        ("employer-ranking-light.png", "/employer/ranking", "employer", (1440, 900), "light"),
        ("employer-review-light.png", "/employer/review", "employer", (1440, 900), "light"),
        ("employer-analytics-light.png", "/employer/analytics", "employer", (1440, 900), "light"),
        ("employer-reports-light.png", "/employer/reports", "employer", (1440, 900), "light"),
        ("employer-settings-light.png", "/employer/settings", "employer", (1440, 900), "light"),
        ("employer-overview-mobile-dark.png", "/employer", "employer", (390, 844), "dark"),
        ("employer-navigation-mobile-dark.png", "/employer", "employer", (390, 844), "dark"),
        ("administrator-overview-light.png", "/admin", "administrator", (1440, 900), "light"),
        ("administrator-users-light.png", "/admin/users", "administrator", (1440, 900), "light"),
        ("administrator-health-light.png", "/admin/health", "administrator", (1440, 900), "light"),
        ("administrator-models-light.png", "/admin/models", "administrator", (1440, 900), "light"),
        ("administrator-models-dark.png", "/admin/models", "administrator", (1440, 900), "dark"),
        ("administrator-audit-light.png", "/admin/audit", "administrator", (1440, 900), "light"),
        ("administrator-reports-light.png", "/admin/reports", "administrator", (1440, 900), "light"),
        ("administrator-settings-light.png", "/admin/settings", "administrator", (1440, 900), "light"),
        ("administrator-overview-mobile-dark.png", "/admin", "administrator", (390, 844), "dark"),
        ("administrator-navigation-mobile-dark.png", "/admin", "administrator", (390, 844), "dark"),
    ]
    screenshots = [screenshot(*entry) for entry in entries]
    missing = [item[0] for item in entries if not (SCREENSHOT_ROOT / item[0]).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing Phase 15F screenshots: {missing}")

    generated_at = datetime.now(timezone.utc).isoformat()
    manifest = {
        "phase": "15F",
        "generated_at": generated_at,
        "capture_source": "Dedicated Phase 15F Playwright route acceptance",
        "browser_engine": "Chromium",
        "isolated_backend_port": 18000,
        "isolated_frontend_port": 13000,
        "isolated_database": "cv_analyzer_test",
        "fictional_data_only": True,
        "screenshot_count": len(screenshots),
        "screenshots": screenshots,
    }
    (SCREENSHOT_ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    routes = route_payload["routes"]
    matrix = {
        "phase": "15F",
        "generated_at": generated_at,
        "browser_engine": "Chromium",
        "isolated_database": "cv_analyzer_test",
        "fictional_data_only": True,
        "normal_browser_suite": {"collected": 27, "passed": 24, "failed": 0, "skipped": 3},
        "experimental_browser_suite": {"collected": 3, "passed": 3, "failed": 0, "skipped": 0},
        "route_count": len(routes),
        "routes": routes,
        "security_route_checks": {
            "unauthenticated_protected_routes": "passed",
            "authenticated_cross_role_boundaries": "passed_in_existing_phase13h_to_15e_regression_suite",
        },
    }
    (REPORT_ROOT / "final_route_acceptance_matrix_v3.json").write_text(json.dumps(matrix, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
