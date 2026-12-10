from __future__ import annotations

import json
from pathlib import Path

from evaluation.phase14f1.src.nli_adapter import LocalNLIAdapter


ROOT = Path(__file__).resolve().parents[3]


def test_reconstructed_benchmark_is_non_empty_and_leakage_safe() -> None:
    manifest = json.loads((ROOT / "evaluation/phase14f1/data/datasets/cv_integrity_reconstructed_v3.manifest.json").read_text())
    assert manifest["records"] == 5760
    assert manifest["template_family_cross_split"] == 0
    assert manifest["evaluation_eligible"] is False


def test_claim_pair_manifest_is_non_empty_and_leakage_safe() -> None:
    manifest = json.loads((ROOT / "evaluation/phase14f1/data/datasets/cv_claim_pair_nli_v1.manifest.json").read_text())
    assert manifest["records"] == 5760
    assert manifest["template_family_cross_split"] == 0
    assert set(manifest["label_counts"]) == {"entailment", "contradiction", "neutral"}


def test_nli_adapter_requires_actual_config_labels() -> None:
    adapter = LocalNLIAdapter(ROOT / "evaluation/phase14f1/models/nli-MiniLM2-L6-H768")
    output = adapter.predict_one("Alex worked at Maple Analytics.", "Alex never worked at Maple Analytics.")
    assert output["verified_pretrained"] is True
    assert set(output["scores"]) == {"contradiction", "entailment", "neutral"}
    assert adapter.id_to_label == {0: "contradiction", 1: "entailment", 2: "neutral"}
    adapter.release()
