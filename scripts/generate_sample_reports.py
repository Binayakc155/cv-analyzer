import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.report_service import serialize_payload


def main() -> None:
    target = Path("samples/reports")
    target.mkdir(parents=True, exist_ok=True)
    payload = {"scope": "candidate", "resume_count": 1, "skills": ["Python", "FastAPI"], "human_review_required": True, "fictional_sample": True}
    for fmt in ("json", "csv", "pdf"):
        content, _, extension = serialize_payload(payload, fmt, "Fictional CV Analyzer sample")
        (target / f"sample_candidate_dashboard.{extension}").write_bytes(content)


if __name__ == "__main__":
    main()
