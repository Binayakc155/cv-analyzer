import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.report_service import serialize_payload


def main() -> None:
    target = Path("samples/reports")
    target.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(timezone.utc).isoformat()
    samples = {
        "phase13g_candidate_dashboard": (
            "candidate_dashboard",
            "candidate account",
            {"scope": "candidate", "resume_summary": {"count": 1, "processing_status": {"completed": 1}}, "skills": {"canonical_count": 2, "category_distribution": {"backend": 1, "data": 1}}, "applications": {"count": 1, "status_distribution": {"submitted": 1}}, "fictional_sample": True},
        ),
        "phase13g_employer_analytics": (
            "employer_analytics",
            "employer account",
            {"scope": "employer", "jobs": {"total": 1, "status_distribution": {"published": 1}}, "applications": {"total": 1, "status_distribution": {"submitted": 1}}, "ranking": {"result_state_distribution": {"evidence_review": 1}}, "fictional_sample": True},
        ),
        "phase13g_admin_health": (
            "admin_health",
            "administrator account",
            {"scope": "administrator", "users": {"by_role": {"candidate": 1, "employer": 1, "administrator": 1}}, "database": {"status": "ready"}, "model_registry": {"runtime_verified": "historical_offline_verification"}, "fictional_sample": True},
        ),
    }
    for stem, (report_type, subject, payload) in samples.items():
        metadata = {"brand": "CV Analyzer", "report_type": report_type, "generated_at": generated_at, "authorized_subject": subject, "human_review_required": True, "fictional_sample": True, "limitations": ["Fictional sample only; not production telemetry or hiring evidence."]}
        for fmt in ("json", "csv", "pdf"):
            content, _, extension = serialize_payload(payload, fmt, report_type.replace("_", " ").title(), metadata)
            (target / f"{stem}.{extension}").write_bytes(content)


if __name__ == "__main__":
    main()
