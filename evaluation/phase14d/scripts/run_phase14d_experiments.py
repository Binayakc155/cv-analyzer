from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import psutil
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics.pairwise import cosine_similarity


ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "evaluation/phase14d/src"
sys.path.insert(0, str(SRC))
from phase14d.engine import AdvancedScreeningEngineV2
from phase14d.features import as_matrix, extract_features
from phase14d.ranking import ndcg_at_k, recall_at_k

SEED = 1404
PROCESS = psutil.Process()


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def metrics(y_true, scores, records, threshold):
    pred = (scores >= threshold).astype(int)
    groups = {}
    for row, score in zip(records, scores):
        groups.setdefault(row["job_group_id"], []).append((float(score), int(row["label"])))
    return {
        "macro_f1": float(f1_score(y_true, pred, average="macro", zero_division=0)),
        "precision": float(precision_score(y_true, pred, zero_division=0)),
        "recall": float(recall_score(y_true, pred, zero_division=0)),
        "ndcg_at_10": ndcg_at_k(groups, 10),
        "recall_at_5": recall_at_k(groups, 5),
        "threshold_from_validation": float(threshold),
    }


def threshold(y, scores):
    options = [(float(t), f1_score(y, scores >= t, average="macro", zero_division=0)) for t in np.linspace(0.05, 0.95, 19)]
    return max(options, key=lambda item: item[1])[0]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=ROOT / "evaluation/phase14c4/screening/screening_relevance_v2.jsonl")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/advanced_screening_experiments_v2.json")
    parser.add_argument("--checkpoint-dir", type=Path, default=ROOT / "evaluation/phase14d/checkpoints")
    args = parser.parse_args()
    records = read(args.dataset)
    train = [row for row in records if row["split"] == "train"]
    validation = [row for row in records if row["split"] == "validation"]
    test = [row for row in records if row["split"] == "test"]
    y_train = np.asarray([row["label"] for row in train])
    y_val = np.asarray([row["label"] for row in validation])
    y_test = np.asarray([row["label"] for row in test])
    args.checkpoint_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "schema_version": "advanced_screening_experiments_v2",
        "scope": "research_only_screening",
        "dataset": {"path": str(args.dataset.relative_to(ROOT)).replace("\\", "/"), "records": len(records), "splits": {"train": len(train), "validation": len(validation), "test": len(test)}, "synthetic": True, "independent_evaluation": False},
        "environment": {"python": sys.version, "cpu_count": os.cpu_count(), "rss_before_bytes": PROCESS.memory_info().rss, "device": "cpu"},
        "models": {},
        "blocked_or_not_run": [
            {"name": "existing_sbert_new_benchmark", "status": "not_run", "reason": "large local artifact plus bounded available RAM; historical overlap and independent evaluation remain unresolved"},
            {"name": "cross_encoder_reranker", "status": "not_run", "reason": "no approved independent claim-pair/relevance benchmark for this phase"},
            {"name": "lambdamart", "status": "blocked", "reason": "lightgbm is not installed and dependency installation was not approved"},
        ],
    }
    joined_vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, max_features=30000)
    x_train = joined_vectorizer.fit_transform([row["resume_text"] + " [JOB] " + row["job_text"] for row in train])
    x_val = joined_vectorizer.transform([row["resume_text"] + " [JOB] " + row["job_text"] for row in validation])
    x_test = joined_vectorizer.transform([row["resume_text"] + " [JOB] " + row["job_text"] for row in test])
    start = time.perf_counter()
    lexical_model = LogisticRegression(max_iter=250, random_state=SEED, solver="lbfgs")
    lexical_model.fit(x_train, y_train)
    val_scores = lexical_model.predict_proba(x_val)[:, 1]
    test_scores = lexical_model.predict_proba(x_test)[:, 1]
    selected = threshold(y_val, val_scores)
    report["models"]["tfidf_logistic_baseline"] = {"training_seconds": round(time.perf_counter() - start, 4), "feature_count": len(joined_vectorizer.vocabulary_), "metrics": metrics(y_test, test_scores, test, selected), "checkpoint": "evaluation/phase14d/checkpoints/tfidf_logistic_v2.joblib"}
    joblib.dump({"vectorizer": joined_vectorizer, "classifier": lexical_model, "feature_version": "joined_tfidf_v2"}, args.checkpoint_dir / "tfidf_logistic_v2.joblib")

    engine = AdvancedScreeningEngineV2()
    # The engine's score is an actual weighted-fusion comparison, not a fitted
    # classifier. It retains null components and renormalizes available weight.
    fusion_scores = np.asarray([engine.score_candidate(engine.analyze_resume(row), engine.analyze_job(row)).score or 0.0 for row in records])
    by_split = {name: [i for i, row in enumerate(records) if row["split"] == name] for name in ("train", "validation", "test")}
    fusion_val = fusion_scores[by_split["validation"]]
    fusion_test = fusion_scores[by_split["test"]]
    fusion_threshold = threshold(y_val, fusion_val)
    report["models"]["hybrid_weighted_fusion"] = {"training_seconds": 0.0, "metrics": metrics(y_test, fusion_test, test, fusion_threshold), "feature_version": "screening_features_v2", "missingness": "available-weight renormalization; semantic component null"}

    pair_vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, max_features=30000)
    pair_vectorizer.fit([row["resume_text"] for row in train] + [row["job_text"] for row in train])
    resume_matrix = pair_vectorizer.transform([row["resume_text"] for row in records])
    job_matrix = pair_vectorizer.transform([row["job_text"] for row in records])
    lexical_scores = cosine_similarity(resume_matrix, job_matrix).diagonal()
    structured = as_matrix([extract_features(engine.analyze_resume(row), engine.analyze_job(row), float(lexical_scores[index]), None) for index, row in enumerate(records)])
    struct_train, struct_val, struct_test = structured[by_split["train"]], structured[by_split["validation"]], structured[by_split["test"]]
    start = time.perf_counter()
    structured_model = RandomForestClassifier(n_estimators=80, max_depth=8, random_state=SEED, n_jobs=2, class_weight="balanced")
    structured_model.fit(struct_train, y_train)
    struct_val_scores = structured_model.predict_proba(struct_val)[:, 1]
    struct_test_scores = structured_model.predict_proba(struct_test)[:, 1]
    struct_threshold = threshold(y_val, struct_val_scores)
    report["models"]["structured_random_forest"] = {"training_seconds": round(time.perf_counter() - start, 4), "metrics": metrics(y_test, struct_test_scores, test, struct_threshold), "feature_names": ["lexical", "semantic", "mandatory", "preferred", "experience", "education", "certification", "project", "occupation", "evidence", "ambiguity"]}
    joblib.dump(structured_model, args.checkpoint_dir / "structured_random_forest_v2.joblib")

    report["environment"]["rss_after_bytes"] = PROCESS.memory_info().rss
    report["limitations"] = ["All reported labels and metrics are from a public synthetic development reference; they are not hiring accuracy.", "The current benchmark contains template regularities and 847 near-duplicate prefix buckets.", "No model is registered for application use."]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, default=lambda value: float(value) if hasattr(value, "item") else str(value)) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, default=lambda value: float(value) if hasattr(value, "item") else str(value)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
