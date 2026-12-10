from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "evaluation" / "phase14e"))
from src.engine import AdvancedCVIntegrityEngineV2


def engine() -> AdvancedCVIntegrityEngineV2:
    return AdvancedCVIntegrityEngineV2(ROOT / "evaluation/phase14e/knowledge/technology_release_dates_v1.json", ROOT / "models/anomaly_final_v1")


def test_claim_offsets_and_review_contract():
    text = "Experience\nMaple Analytics 2022 to 2019."
    result = engine().analyze_resume(text, "fictional")
    assert result["review_required"] is True
    assert result["fraud_verdict"] is None
    assert all(text[item["start"]:item["end"]] == item["text"] for item in result["claims"])
    assert result["assessment"]["status"] == "evidence_supported_contradiction"


def test_legitimate_overlap_remains_review_signal():
    result = engine().analyze_resume("Experience\nNorthstar Systems 2020 to 2023, full-time. Freelance mentoring 2021 to 2022 on weekends.", "fictional")
    assert result["assessment"]["status"] == "potential_inconsistency"
    assert any(item["category"] == "legitimate_overlap_for_review" for item in result["assessment"]["potential_inconsistencies"])
    assert result["fraud_verdict"] is None


def test_autoencoder_is_loaded_only_when_configured():
    result = engine().analyze_resume("Experience\nMaple Analytics 2020 to 2022 for 2 years.", "fictional")
    assert result["experimental_autoencoder"]["status"] == "executed"
    assert result["model_provenance"]["existing_anomaly_model_reused"] is True


def test_challenge_manifest_is_synthetic_only():
    path = ROOT / "evaluation/phase14e/data/challenge/cv_integrity_challenge_v1.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 12
    assert all(row["evaluation_eligible"] is False for row in rows)
    assert all(row["label_status"] == "synthetic_development_only" for row in rows)
