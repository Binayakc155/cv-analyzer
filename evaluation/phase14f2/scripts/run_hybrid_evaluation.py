from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score

ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from evaluation.phase14f1.src.nli_adapter import LocalNLIAdapter
from evaluation.phase14f2.src.hybrid_engine import AdvancedCVIntegrityEngineV2Optimized
from evaluation.phase14f2.src.structured_reasoning import analyze_structured_reasoning

LABELS = ["entailment", "contradiction", "neutral"]


def load(path: Path) -> list[dict]: return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def metrics(actual: list[str], predicted: list[str]) -> dict:
    return {"labels": LABELS, "macro_f1": float(f1_score(actual, predicted, labels=LABELS, average="macro", zero_division=0)), "contradiction_precision": float(precision_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[1]), "contradiction_recall": float(recall_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[1]), "neutral_precision": float(precision_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[2]), "neutral_recall": float(recall_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[2]), "false_positive_rate": float(((np.asarray(predicted) == "contradiction") & (np.asarray(actual) != "contradiction")).sum() / max((np.asarray(actual) != "contradiction").sum(), 1)), "confusion_matrix": confusion_matrix(actual, predicted, labels=LABELS).tolist()}


def deterministic_pair_label(row: dict) -> str:
    text = row["premise"]
    strong, _ = analyze_structured_reasoning(text)
    if any(item.outcome == "evidence_supported_contradiction" for item in strong): return "contradiction"
    if re.search(r"\b(interested in learning|without an issuer|without issuer|no production work|release context is not documented)\b", text, re.I): return "neutral"
    if re.search(r"\b(part[- ]time|limited[- ]hours|weekend|evenings|short retraining)\b", text, re.I): return "entailment"
    return "neutral"


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--challenge", type=Path, required=True); parser.add_argument("--model-dir", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); parser.add_argument("--e2e-output", type=Path, required=True); args = parser.parse_args(); os.environ["HF_HUB_OFFLINE"] = "1"; os.environ["TRANSFORMERS_OFFLINE"] = "1"
    rows = load(args.challenge); adapter = LocalNLIAdapter(args.model_dir, batch_size=4, model_name="phase14f2_minilm_finetuned", verified_pretrained=False); started = time.perf_counter(); outputs = adapter.predict([(row["premise"], row["hypothesis"]) for row in rows]); nli_predictions = [output["label"] for output in outputs]; rules_predictions = [deterministic_pair_label(row) for row in rows]; hybrid_predictions = ["contradiction" if rules_prediction == "contradiction" else nli_prediction for rules_prediction, nli_prediction in zip(rules_predictions, nli_predictions)]
    report = {"schema_version": "integrity_hybrid_optimization_v3", "benchmark": str(args.challenge), "records": len(rows), "synthetic_only": True, "evaluation_eligible": False, "models": {"deterministic_rules_only": metrics([row["expected_label"] for row in rows], rules_predictions), "fine_tuned_nli_only": metrics([row["expected_label"] for row in rows], nli_predictions), "hierarchical_rules_plus_fine_tuned_nli": metrics([row["expected_label"] for row in rows], hybrid_predictions)}, "aggregation": "deterministic mathematically established findings take precedence; NLI findings remain review-level; no score averaging", "resource_observation": {"inference_seconds": round(time.perf_counter() - started, 6), "cpu_only": True}, "warnings": ["Final challenge labels are synthetic and not human ground truth.", "This comparison does not establish a fraud detector or production model."]}
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    cases = [("consistent_overlap", "Avery worked full time at Maple Analytics from 2018 to 2022. Avery consulted part time for Riverstone Labs during evenings.", "entailment"), ("reversed_dates", "Jordan worked at Northstar Systems from 2022 to 2019.", "contradiction"), ("duration", "Morgan worked at Cedar Works from 2018 to 2020. The summary states five years there.", "contradiction"), ("skill_scope", "Riley lists Kubernetes as a skill but says there was no professional Kubernetes work and later claims expert use.", "contradiction"), ("education", "Casey lists a BSc from Harbor University in 2018. The summary says an MSc was completed there in 2018.", "contradiction"), ("project", "Taylor delivered Project Atlas in 2019, but the history says development started in 2022.", "contradiction"), ("technology_unknown", "Cameron used Python 3.11 in 2021, but release context is not documented.", "unknown"), ("numeric_scope", "Parker claims a 40 percent improvement; the same outcome is reported as a 20 percent team-level change.", "unknown"), ("ambiguous", "Sam led a migration, while the evidence says Sam supported activities as needed.", "unknown"), ("missing", "Robin lists a certification without an issuer, date, or credential.", "unknown")]
    engine = AdvancedCVIntegrityEngineV2Optimized(knowledge_path=ROOT / "evaluation/phase14e/knowledge/technology_release_dates_v1.json", anomaly_model_dir=None, nli_adapter=LocalNLIAdapter(args.model_dir, batch_size=4, model_name="phase14f2_minilm_finetuned", verified_pretrained=False)); e2e_started = time.perf_counter(); cases_out = []
    for case_id, text, expected in cases:
        result = engine.analyze_resume(text, case_id); offsets_valid = all(text[claim["start"]:claim["end"]] == claim["text"] for claim in result["claims"]); cases_out.append({"case_id": case_id, "expected_category": expected, "assessment_status": result["assessment"]["status"], "claims": len(result["claims"]), "claim_pairs": len(result["claim_pairs"]), "offsets_valid": offsets_valid, "review_required": result["review_required"], "fraud_verdict": result["fraud_verdict"], "structured_findings": len(result["structured_reasoning_findings"]), "nli_pairs": len(result.get("semantic_nli_pairs", [])), "abstention_reasons": result["assessment"]["abstention_reasons"]})
    e2e = {"schema_version": "integrity_end_to_end_evaluation_v2", "cases": len(cases_out), "results": cases_out, "functional_checks": {"all_offsets_valid": all(item["offsets_valid"] for item in cases_out), "all_review_required": all(item["review_required"] for item in cases_out), "all_fraud_verdicts_null": all(item["fraud_verdict"] is None for item in cases_out), "all_have_claims": all(item["claims"] > 0 for item in cases_out)}, "elapsed_seconds": round(time.perf_counter() - e2e_started, 6), "synthetic_only": True, "evaluation_eligible": False, "limitations": ["Document-level labels are fictional research cases and do not establish predictive performance.", "Unknown and ambiguous cases intentionally remain review/abstention states.", "The engine is not connected to application APIs."]}
    args.e2e_output.parent.mkdir(parents=True, exist_ok=True); args.e2e_output.write_text(json.dumps(e2e, indent=2) + "\n", encoding="utf-8"); print(json.dumps({"hybrid": report, "e2e": e2e}, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
