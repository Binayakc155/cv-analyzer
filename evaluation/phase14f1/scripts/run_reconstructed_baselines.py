from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score

LABELS = ["contradicts", "consistent", "unknown"]


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def metric(actual: list[str], predicted: list[str]) -> dict:
    binary_actual = np.asarray(actual) == "contradicts"
    binary_pred = np.asarray(predicted) == "contradicts"
    return {"macro_f1": float(f1_score(actual, predicted, labels=LABELS, average="macro", zero_division=0)), "contradiction_precision": float(precision_score(binary_actual, binary_pred, zero_division=0)), "contradiction_recall": float(recall_score(binary_actual, binary_pred, zero_division=0)), "confusion_matrix": confusion_matrix(actual, predicted, labels=LABELS).tolist(), "labels": LABELS}


def structured(rows: list[dict]) -> np.ndarray:
    values = []
    for row in rows:
        text = row["text"].lower()
        values.append([len(text), len(text.split()), len(re.findall(r"\b(?:19|20)\d{2}\b", text)), int(bool(re.search(r"\b(no|not|never|without|denies)\b", text))), text.count("and"), len(set(text.split()))])
    return np.asarray(values, dtype=np.float32)


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--dataset", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args()
    rows = load(args.dataset); train = [row for row in rows if row["split"] == "train"]; validation = [row for row in rows if row["split"] == "validation"]; test = [row for row in rows if row["split"] == "test"]
    result = {"schema_version": "integrity_semantic_integration_v1", "dataset": str(args.dataset), "train_records": len(train), "validation_records": len(validation), "test_records": len(test), "synthetic_only": True, "evaluation_eligible": False, "baseline_results": {}}
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=30000, sublinear_tf=True)
    x_train = vectorizer.fit_transform([row["text"] for row in train]); x_test = vectorizer.transform([row["text"] for row in test]); y_train = [row["relation"] for row in train]; y_test = [row["relation"] for row in test]
    started = time.perf_counter(); model = LogisticRegression(max_iter=250, class_weight="balanced", random_state=141); model.fit(x_train, y_train); pred = model.predict(x_test).tolist()
    result["baseline_results"]["tfidf_logistic_regression"] = {**metric(y_test, pred), "training_seconds": round(time.perf_counter() - started, 6), "features": int(x_train.shape[1])}
    started = time.perf_counter(); forest = RandomForestClassifier(n_estimators=100, max_depth=10, class_weight="balanced", random_state=141, n_jobs=2); forest.fit(structured(train), y_train); pred = forest.predict(structured(test)).tolist()
    result["baseline_results"]["structured_random_forest"] = {**metric(y_test, pred), "training_seconds": round(time.perf_counter() - started, 6)}
    result["warnings"] = ["These baselines are re-fit only on the reconstructed synthetic development benchmark.", "No result is evidence of real-world validity or human-labelled performance."]
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8"); print(json.dumps(result, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
