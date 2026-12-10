from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import f1_score, precision_score, recall_score

ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from evaluation.phase14f1.src.engine_v2 import AdvancedCVIntegrityEngineV2Semantic
from evaluation.phase14f1.src.nli_adapter import LocalNLIAdapter
from evaluation.phase14f2.src.structured_reasoning import analyze_structured_reasoning


def load(path: Path) -> list[dict]: return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def binary(actual: list[str], predicted: list[str]) -> dict:
    a = np.asarray(actual) == "contradiction"; p = np.asarray(predicted) == "contradiction"
    return {"contradiction_precision": float(precision_score(a, p, zero_division=0)), "contradiction_recall": float(recall_score(a, p, zero_division=0)), "macro_f1_binary": float(f1_score(a, p, zero_division=0))}


def rule_label(row: dict) -> str:
    findings, _ = analyze_structured_reasoning(row["premise"])
    if any(item.outcome == "evidence_supported_contradiction" for item in findings): return "contradiction"
    return "neutral"


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--challenge", type=Path, required=True); parser.add_argument("--model-dir", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args(); os.environ["HF_HUB_OFFLINE"] = "1"; os.environ["TRANSFORMERS_OFFLINE"] = "1"
    rows = load(args.challenge); adapter = LocalNLIAdapter(args.model_dir, batch_size=4, model_name="phase14f2_minilm_finetuned", verified_pretrained=False); base_outputs = adapter.predict([(row["premise"], row["hypothesis"]) for row in rows]); base_labels = [output["label"] for output in base_outputs]; expected = [row["expected_label"] for row in rows]
    transformed = [{**row, "premise": "  " + row["premise"].upper().replace(".", " . ") + "  ", "hypothesis": "  " + row["hypothesis"].lower() + "  "} for row in rows]; transformed_outputs = adapter.predict([(row["premise"], row["hypothesis"]) for row in transformed]); transformed_labels = [output["label"] for output in transformed_outputs]
    ablation = {"rules_only": binary(expected, [rule_label(row) for row in rows]), "fine_tuned_nli_only": binary(expected, base_labels), "rules_plus_nli_hierarchical": binary(expected, ["contradiction" if rule_label(row) == "contradiction" else label for row, label in zip(rows, base_labels)])}
    robustness = {"case_and_whitespace_perturbation": {"records": len(rows), "label_invariance": sum(left == right for left, right in zip(base_labels, transformed_labels)) / max(len(rows), 1), "base_labels": base_labels, "perturbed_labels": transformed_labels}}
    nli_engine = AdvancedCVIntegrityEngineV2Semantic(knowledge_path=ROOT / "evaluation/phase14e/knowledge/technology_release_dates_v1.json", anomaly_model_dir=None, nli_adapter=adapter); anomaly_engine = None
    try:
        from evaluation.phase14e.src.engine import AdvancedCVIntegrityEngineV2
        anomaly_engine = AdvancedCVIntegrityEngineV2(knowledge_path=ROOT / "evaluation/phase14e/knowledge/technology_release_dates_v1.json", anomaly_model_dir=ROOT / "models/anomaly_final_v1")
    except Exception:
        pass
    anomaly_cases = []
    if anomaly_engine:
        for index, row in enumerate(rows[:10]):
            result = anomaly_engine.analyze_resume(row["premise"], f"ablation:{index}"); anomaly_cases.append({"record_id": row["claim_pair_id"], "status": result["experimental_autoencoder"]["status"], "records": result["experimental_autoencoder"].get("records", 0)})
    report = {"schema_version": "integrity_robustness_v3", "benchmark": str(args.challenge), "records": len(rows), "synthetic_only": True, "evaluation_eligible": False, "ablation": ablation, "robustness": robustness, "anomaly_ablation": {"status": "executed" if anomaly_cases else "not_executed", "cases": anomaly_cases, "definitive_decision_use": False}, "warnings": ["Robustness and ablation records are synthetic.", "The autoencoder remains an experimental signal and is excluded from definitive contradiction decisions.", "No result is a fraud probability or production qualification."]}; args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8"); print(json.dumps(report, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
