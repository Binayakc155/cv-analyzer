from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "evaluation/phase14d/src"))
from phase14d.features import as_matrix, extract_features
from phase14d.fusion import DEFAULT_WEIGHTS, weighted_fusion
from phase14d.engine import AdvancedScreeningEngineV2
from phase14d.ranking import ndcg_at_k, recall_at_k


def read(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def threshold(labels, scores):
    return float(max(((t, f1_score(labels, scores >= t, average="macro", zero_division=0)) for t in np.linspace(0.05, 0.95, 19)), key=lambda item: item[1])[0])


def metrics(records, scores, val_labels, val_scores):
    labels = np.asarray([row["label"] for row in records]); selected = threshold(val_labels, val_scores); pred = scores >= selected
    groups = defaultdict(list)
    for row, score in zip(records, scores): groups[row["job_group_id"]].append((float(score), int(row["label"])))
    return {"macro_f1": float(f1_score(labels, pred, average="macro", zero_division=0)), "precision": float(precision_score(labels, pred, zero_division=0)), "recall": float(recall_score(labels, pred, zero_division=0)), "ndcg_at_10": ndcg_at_k(groups, 10), "recall_at_5": recall_at_k(groups, 5), "threshold_from_validation": selected, "groups": len(groups)}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--output", type=Path, default=ROOT / "reports/screening_hybrid_experiments_v3.json"); parser.add_argument("--checkpoint-dir", type=Path, default=ROOT / "evaluation/phase14d2/checkpoints"); args = parser.parse_args()
    rows = read(ROOT / "evaluation/phase14c4/screening/screening_relevance_v2.jsonl")
    train = [row for row in rows if row["split"] == "train"]; validation = [row for row in rows if row["split"] == "validation"]; test = [row for row in rows if row["split"] == "test"]
    y_train = np.asarray([row["label"] for row in train]); y_val = np.asarray([row["label"] for row in validation]); y_test = np.asarray([row["label"] for row in test])
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, max_features=30000); vectorizer.fit([row["resume_text"] for row in train] + [row["job_text"] for row in train])
    all_resume = vectorizer.transform([row["resume_text"] for row in rows]); all_job = vectorizer.transform([row["job_text"] for row in rows]); lexical = cosine_similarity(all_resume, all_job).diagonal()
    engine = AdvancedScreeningEngineV2(); feature_vectors = [extract_features(engine.analyze_resume(row), engine.analyze_job(row), float(lexical[index]), None) for index, row in enumerate(rows)]; features = as_matrix(feature_vectors)
    index = {split: [i for i, row in enumerate(rows) if row["split"] == split] for split in ("train", "validation", "test")}; x_train, x_val, x_test = features[index["train"]], features[index["validation"]], features[index["test"]]
    report = {"schema_version": "screening_hybrid_experiments_v3", "dataset": {"records": len(rows), "synthetic": True, "independent_evaluation": False}, "models": {}, "available_feature_rates": {name: float(np.mean([vector.values.get(name) is not None for vector in feature_vectors])) for name in feature_vectors[0].values}}
    args.checkpoint_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter(); logistic = LogisticRegression(max_iter=250, random_state=1404); logistic.fit(x_train, y_train); val = logistic.predict_proba(x_val)[:, 1]; test_scores = logistic.predict_proba(x_test)[:, 1]; report["models"]["logistic_hybrid"] = {"training_seconds": round(time.perf_counter() - started, 4), "metrics": metrics(test, test_scores, y_val, val), "feature_names": list(feature_vectors[0].values)}; joblib.dump(logistic, args.checkpoint_dir / "logistic_hybrid_v3.joblib")
    started = time.perf_counter(); forest = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=1404, n_jobs=2, class_weight="balanced"); forest.fit(x_train, y_train); val = forest.predict_proba(x_val)[:, 1]; test_scores = forest.predict_proba(x_test)[:, 1]; report["models"]["random_forest_hybrid"] = {"training_seconds": round(time.perf_counter() - started, 4), "metrics": metrics(test, test_scores, y_val, val)}; joblib.dump(forest, args.checkpoint_dir / "random_forest_hybrid_v3.joblib")
    started = time.perf_counter(); boosted = HistGradientBoostingClassifier(max_iter=120, learning_rate=0.08, max_leaf_nodes=15, l2_regularization=0.1, random_state=1404); boosted.fit(x_train, y_train); val = boosted.predict_proba(x_val)[:, 1]; test_scores = boosted.predict_proba(x_test)[:, 1]; report["models"]["hist_gradient_boosting_hybrid"] = {"training_seconds": round(time.perf_counter() - started, 4), "metrics": metrics(test, test_scores, y_val, val)}; joblib.dump(boosted, args.checkpoint_dir / "hist_gradient_boosting_hybrid_v3.joblib")
    weighted_test = np.asarray([weighted_fusion(feature_vectors[i])[0] or 0.0 for i in index["test"]]); weighted_val = np.asarray([weighted_fusion(feature_vectors[i])[0] or 0.0 for i in index["validation"]]); report["models"]["weighted_fusion_baseline"] = {"training_seconds": 0.0, "metrics": metrics(test, weighted_test, y_val, weighted_val), "weights": DEFAULT_WEIGHTS, "semantic_component": "null"}
    report["interpretation"] = ["Learned hybrid models use lexical and structured fields available at inference; semantic similarity is null in this full synthetic run.", "Weighted fusion is fixed and not learned, so its underperformance is evidence that its weights/features are not validated for this corpus; it does not prove a production weakness.", "Neural fusion was not trained because no independent labelled benchmark or approved training gate exists."]
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8"); print(json.dumps(report, indent=2))


if __name__ == "__main__": main()
