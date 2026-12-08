from pathlib import Path

from scripts.audit_model_artifacts import audit


def test_audit_reports_file_metadata() -> None:
    artifact = Path(__file__).parents[1] / "scripts" / "audit_model_artifacts.py"

    report = audit(artifact.parent)

    assert report["root_exists"] is True
    assert report["file_count"] >= 1
    assert report["total_size_bytes"] >= artifact.stat().st_size
    assert any(item["category"] == "python_module" for item in report["files"])
