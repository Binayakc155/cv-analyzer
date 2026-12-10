from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "evaluation/phase14e"))
from src.ner_adapter import run_existing_ner_probe


def main() -> int:
    text = "Avery Morgan\nEmail avery@example.invalid\nExperience\nMaple Analytics 2020 to 2023\nSkills Python and SQL"
    try:
        result = run_existing_ner_probe(ROOT, text)
    except Exception as exc:
        result = {"status": "blocked", "error_type": type(exc).__name__, "error": str(exc), "offline_local_only": True}
    result.update({"schema_version": "cv_integrity_ner_adapter_verification_v1", "fictional_input": True, "credentials_or_private_data": False})
    path = ROOT / "reports/cv_integrity_ner_adapter_verification_v1.json"; path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8"); print(json.dumps(result, indent=2)); return 0 if result["status"] == "passed" else 1


if __name__ == "__main__": raise SystemExit(main())
