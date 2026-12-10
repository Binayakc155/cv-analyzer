from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import psutil
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "evaluation" / "phase14e"))
from src.engine import AdvancedCVIntegrityEngineV2

LABELS = ["contradicts", "consistent", "unknown"]
PROCESS = psutil.Process()


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def binary_metrics(actual: list[str], predicted: list[str]) -> dict:
    contradiction = lambda values: np.asarray(values) == "contradicts"
    actual_c = contradiction(actual); predicted_c = contradiction(predicted)
    non_c = ~actual_c
    return {"macro_f1": float(f1_score(actual, predicted, labels=LABELS, average="macro", zero_division=0)), "contradiction_precision": float(precision_score(actual_c, predicted_c, zero_division=0)), "contradiction_recall": float(recall_score(actual_c, predicted_c, zero_division=0)), "false_positive_rate": float((predicted_c & non_c).sum() / max(non_c.sum(), 1)), "confusion_matrix": confusion_matrix(actual, predicted, labels=LABELS).tolist(), "labels": LABELS}


def structured_features(records: list[dict]) -> np.ndarray:
    values = []
    for row in records:
        text = row.get("text", "").lower()
        numbers = re.findall(r"\b(?:19|20)\d{2}\b", text)
        years = re.findall(r"\b\d+(?:\.\d+)?\s+years?\b", text)
        values.append([len(text), len(text.split()), len(numbers), len(years), int(bool(re.search(r"\b(no|not|never|without)\b", text))), int("unknown" in text or "requires verification" in text), text.count("%"), len(set(text.split()))])
    return np.asarray(values, dtype=np.float32)


def engine_label(engine: AdvancedCVIntegrityEngineV2, row: dict) -> str:
    result = engine.analyze_resume(row["text"], row["record_id"])
    status = result["assessment"]["status"]
    return {"evidence_supported_contradiction": "contradicts", "potential_inconsistency": "unknown", "no_contradiction_detected": "consistent", "insufficient_evidence": "unknown"}[status]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--challenge", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--checkpoint-dir", type=Path, required=True)
    args = parser.parse_args()
    records = load(args.dataset)
    train = [r for r in records if r.get("split") == "train"]
    test = [r for r in records if r.get("split") == "test"]
    y_train = [r["relation"] for r in train]; y_test = [r["relation"] for r in test]
    result = {"schema_version": "cv_integrity_semantic_experiments_v2", "dataset": str(args.dataset), "records": len(records), "train_records": len(train), "test_records": len(test), "synthetic_only": True, "independent_evaluation": False, "model_results": {}, "blocked": [{"name": "pretrained_nli", "status": "blocked", "reason": "No local NLI checkpoint or acquired SNLI/MultiNLI transfer sample is available; no automatic download was performed."}]}
    before = PROCESS.memory_info().rss
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=30000, sublinear_tf=True)
    x_train = vectorizer.fit_transform([r["text"] for r in train]); x_test = vectorizer.transform([r["text"] for r in test])
    started = time.perf_counter()
    logistic = LogisticRegression(max_iter=250, random_state=1404, class_weight="balanced")
    logistic.fit(x_train, y_train)
    result["model_results"]["tfidf_logistic_regression"] = {**binary_metrics(y_test, logistic.predict(x_test).tolist()), "features": int(x_train.shape[1]), "training_seconds": round(time.perf_counter() - started, 6)}
    started = time.perf_counter()
    forest = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=1404, n_jobs=2, class_weight="balanced")
    forest.fit(structured_features(train), y_train)
    result["model_results"]["structured_random_forest"] = {**binary_metrics(y_test, forest.predict(structured_features(test)).tolist()), "training_seconds": round(time.perf_counter() - started, 6)}
    started = time.perf_counter()
    hgb = HistGradientBoostingClassifier(max_iter=80, max_leaf_nodes=15, random_state=1404)
    hgb.fit(structured_features(train), np.asarray(y_train, dtype=object))
    result["model_results"]["structured_histogram_gradient_boosting"] = {**binary_metrics(y_test, hgb.predict(structured_features(test)).tolist()), "training_seconds": round(time.perf_counter() - started, 6)}
    engine = AdvancedCVIntegrityEngineV2(knowledge_path=ROOT / "evaluation/phase14e/knowledge/technology_release_dates_v1.json", anomaly_model_dir=ROOT / "models/anomaly_final_v1")
    started = time.perf_counter()
    rule_predictions = [engine_label(engine, row) for row in test]
    result["model_results"]["unified_research_engine"] = {**binary_metrics(y_test, rule_predictions), "training_seconds": 0.0, "inference_seconds": round(time.perf_counter() - started, 6), "pretrained_nli": False, "existing_autoencoder_used": True}
    challenge = load(args.challenge)
    challenge_predictions = [engine_label(engine, row) for row in challenge]
    result["challenge"] = {"records": len(challenge), "actual_labels_are_synthetic": True, "metrics": binary_metrics([r["relation"] for r in challenge], challenge_predictions), "category_results": [{"record_id": row["record_id"], "category": row["category"], "expected_relation": row["relation"], "predicted_relation": pred} for row, pred in zip(challenge, challenge_predictions)]}
    result["resource_observation"] = {"rss_before_bytes": before, "rss_after_bytes": PROCESS.memory_info().rss, "cpu_count": psutil.cpu_count(logical=True), "gpu_verified": False}
    result["warnings"] = ["All labels are synthetic development labels and not human ground truth.", "Perfect or near-perfect synthetic scores may reflect template or lexical shortcuts.", "The unified engine returns review observations, not fake/genuine decisions or fraud probabilities."]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
