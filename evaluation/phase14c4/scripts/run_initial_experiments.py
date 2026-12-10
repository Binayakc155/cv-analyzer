"""Run bounded CPU baselines on synthetic Phase 14C-4 development data."""

from __future__ import annotations

import argparse
import json
import re
import time
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
import psutil
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (confusion_matrix, f1_score, precision_score,
                             recall_score)
from sklearn.metrics.pairwise import cosine_similarity


SEED = 1404
PROCESS = psutil.Process()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def rss_bytes() -> int:
    return PROCESS.memory_info().rss


def ranking_metrics(records: list[dict], scores: np.ndarray) -> dict:
    grouped = {}
    for row, score in zip(records, scores):
        grouped.setdefault(row["job_group_id"], []).append((float(score), int(row["label"])))
    ndcgs = []
    recalls = []
    for values in grouped.values():
        ordered = sorted(values, reverse=True)
        top = ordered[:10]
        dcg = sum((2 ** label - 1) / np.log2(index + 2) for index, (_, label) in enumerate(top))
        ideal = sorted((label for _, label in values), reverse=True)[:10]
        idcg = sum((2 ** label - 1) / np.log2(index + 2) for index, label in enumerate(ideal))
        ndcgs.append(dcg / idcg if idcg else 0.0)
        positives = sum(label for _, label in values)
        recalls.append(sum(label for _, label in ordered[:5]) / positives if positives else 0.0)
    return {"groups": len(grouped), "ndcg_at_10": float(np.mean(ndcgs)) if ndcgs else 0.0, "recall_at_5": float(np.mean(recalls)) if recalls else 0.0}


def classification_metrics(y_true, y_pred, scores=None, records=None) -> dict:
    result = {
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
    }
    if scores is not None and records is not None:
        result.update(ranking_metrics(records, scores))
    return result


def structured_screening_features(records: list[dict]) -> np.ndarray:
    values = []
    education_order = {"High School": 0, "BA": 1, "BSc": 1, "MSc": 2, "MBA": 2}
    for row in records:
        mandatory = set(row.get("mandatory_skills", []))
        preferred = set(row.get("preferred_skills", []))
        resume = set(row.get("resume_skills", []))
        values.append([
            len(resume & mandatory) / max(len(mandatory), 1),
            len(resume & preferred) / max(len(preferred), 1),
            float(row.get("years_experience", 0) >= row.get("required_years", 0)),
            min(float(row.get("years_experience", 0)) / max(float(row.get("required_years", 0)), 1.0), 10.0),
            float(education_order.get(row.get("education"), 0) >= education_order.get(row.get("required_education"), 0)),
            float(row.get("role", "").lower() in row.get("job_title", "").lower()),
        ])
    return np.asarray(values, dtype=np.float32)


def select_threshold(y_true, scores) -> float:
    best = (0.5, -1.0)
    for threshold in np.linspace(0.05, 0.95, 19):
        value = f1_score(y_true, scores >= threshold, zero_division=0)
        if value > best[1]:
            best = (float(threshold), float(value))
    return best[0]


def run_screening(path: Path, checkpoint_dir: Path) -> dict:
    records = read_jsonl(path)
    train = [row for row in records if row["split"] == "train"]
    validation = [row for row in records if row["split"] == "validation"]
    test = [row for row in records if row["split"] == "test"]
    report = {"dataset": str(path).replace("\\", "/"), "records": len(records), "splits": {"train": len(train), "validation": len(validation), "test": len(test)}, "models": {}, "memory_before_bytes": rss_bytes()}
    checkpoint_dir.mkdir(parents=True, exist_ok=True)

    started = time.perf_counter()
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=30000, sublinear_tf=True)
    train_text = [row["resume_text"] + " [JOB] " + row["job_text"] for row in train]
    validation_text = [row["resume_text"] + " [JOB] " + row["job_text"] for row in validation]
    test_text = [row["resume_text"] + " [JOB] " + row["job_text"] for row in test]
    x_train = vectorizer.fit_transform(train_text)
    x_validation = vectorizer.transform(validation_text)
    x_test = vectorizer.transform(test_text)
    y_train = np.asarray([row["label"] for row in train])
    y_validation = np.asarray([row["label"] for row in validation])
    y_test = np.asarray([row["label"] for row in test])
    classifier = LogisticRegression(max_iter=250, random_state=SEED, solver="lbfgs")
    classifier.fit(x_train, y_train)
    test_scores = classifier.predict_proba(x_test)[:, 1]
    test_pred = (test_scores >= select_threshold(y_validation, classifier.predict_proba(x_validation)[:, 1])).astype(int)
    report["models"]["tfidf_logistic_regression"] = {"training_seconds": time.perf_counter() - started, "metrics": classification_metrics(y_test, test_pred, test_scores, test), "feature_count": len(vectorizer.vocabulary_)}
    joblib.dump({"vectorizer": vectorizer, "classifier": classifier}, checkpoint_dir / "screening_tfidf_logistic_v1.joblib")

    started = time.perf_counter()
    structured = structured_screening_features(records)
    index = {"train": [i for i, row in enumerate(records) if row["split"] == "train"], "validation": [i for i, row in enumerate(records) if row["split"] == "validation"], "test": [i for i, row in enumerate(records) if row["split"] == "test"]}
    model = RandomForestClassifier(n_estimators=80, max_depth=8, random_state=SEED, n_jobs=2, class_weight="balanced")
    model.fit(structured[index["train"]], y_train)
    structured_scores = model.predict_proba(structured[index["test"]])[:, 1]
    structured_val_scores = model.predict_proba(structured[index["validation"]])[:, 1]
    structured_threshold = select_threshold(y_validation, structured_val_scores)
    structured_pred = (structured_scores >= structured_threshold).astype(int)
    report["models"]["structured_random_forest"] = {"training_seconds": time.perf_counter() - started, "metrics": classification_metrics(y_test, structured_pred, structured_scores, test), "threshold_selected_on": "validation"}
    joblib.dump(model, checkpoint_dir / "screening_structured_random_forest_v1.joblib")

    started = time.perf_counter()
    separate = TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=30000)
    separate.fit([row["resume_text"] for row in train] + [row["job_text"] for row in train])
    resume_test = separate.transform([row["resume_text"] for row in test])
    job_test = separate.transform([row["job_text"] for row in test])
    resume_val = separate.transform([row["resume_text"] for row in validation])
    job_val = separate.transform([row["job_text"] for row in validation])
    cosine_test = cosine_similarity(resume_test, job_test).diagonal()
    cosine_val = cosine_similarity(resume_val, job_val).diagonal()
    cosine_threshold = select_threshold(y_validation, cosine_val)
    cosine_pred = (cosine_test >= cosine_threshold).astype(int)
    report["models"]["tfidf_cosine"] = {"training_seconds": time.perf_counter() - started, "metrics": classification_metrics(y_test, cosine_pred, cosine_test, test), "threshold_selected_on": "validation"}

    report["memory_after_bytes"] = rss_bytes()
    report["peak_memory_observation_bytes"] = report["memory_after_bytes"]
    return report


def integrity_features(records: list[dict]) -> np.ndarray:
    values = []
    for row in records:
        text = row["text"].lower()
        years = re.findall(r"\b(?:19|20)\d{2}\b", text)
        values.append([
            len(text), len(text.split()), len(years), float(bool(re.search(r"\b(\d{4}) to (\d{4})\b", text))), float("no " in text or "never " in text), float("expert" in text), float("external" in text or "no issuer" in text), float(text.count("reduced build time")),
        ])
    return np.asarray(values, dtype=np.float32)


def rule_label(text: str) -> str:
    text_lower = text.lower()
    reversed_range = any(int(start) > int(end) for start, end in re.findall(r"\b(\d{4}) to (\d{4})\b", text_lower))
    if reversed_range or (("no professional experience" in text_lower or "never worked" in text_lower) and "expert" in text_lower) or "different degree" in text_lower or "expired" in text_lower:
        return "contradicts"
    if any(term in text_lower for term in ("external release history", "no issuer", "interested in learning", "supported migration", "based in kathmandu", "reduced build time")):
        return "unknown"
    return "consistent"


def run_integrity(path: Path, checkpoint_dir: Path) -> dict:
    records = read_jsonl(path)
    train = [row for row in records if row["split"] == "train"]
    validation = [row for row in records if row["split"] == "validation"]
    test = [row for row in records if row["split"] == "test"]
    labels = ["contradicts", "consistent", "unknown"]
    report = {"dataset": str(path).replace("\\", "/"), "records": len(records), "splits": {"train": len(train), "validation": len(validation), "test": len(test)}, "models": {}, "memory_before_bytes": rss_bytes()}
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=30000, sublinear_tf=True)
    x_train = vectorizer.fit_transform([row["text"] for row in train])
    x_test = vectorizer.transform([row["text"] for row in test])
    y_train = np.asarray([labels.index(row["relation"]) for row in train])
    y_test = np.asarray([labels.index(row["relation"]) for row in test])
    classifier = LogisticRegression(max_iter=250, random_state=SEED, solver="lbfgs")
    classifier.fit(x_train, y_train)
    pred = classifier.predict(x_test)
    report["models"]["tfidf_logistic_regression"] = {"training_seconds": time.perf_counter() - started, "macro_f1": float(f1_score(y_test, pred, average="macro", zero_division=0)), "contradiction_precision": float(precision_score(y_test == 0, pred == 0, zero_division=0)), "contradiction_recall": float(recall_score(y_test == 0, pred == 0, zero_division=0)), "confusion_matrix": confusion_matrix(y_test, pred).tolist(), "labels": labels, "category_metrics": {category: {"records": sum(row["category"] == category for row in test), "predicted_contradiction": sum(row["category"] == category and pred[index] == 0 for index, row in enumerate(test))} for category in sorted({row["category"] for row in test})}}
    joblib.dump({"vectorizer": vectorizer, "classifier": classifier, "labels": labels}, checkpoint_dir / "integrity_tfidf_logistic_v1.joblib")

    started = time.perf_counter()
    all_features = integrity_features(records)
    index = {split: [i for i, row in enumerate(records) if row["split"] == split] for split in ("train", "validation", "test")}
    structured_model = RandomForestClassifier(n_estimators=80, max_depth=8, random_state=SEED, n_jobs=2, class_weight="balanced")
    structured_model.fit(all_features[index["train"]], y_train)
    structured_pred = structured_model.predict(all_features[index["test"]])
    report["models"]["structured_random_forest"] = {"training_seconds": time.perf_counter() - started, "macro_f1": float(f1_score(y_test, structured_pred, average="macro", zero_division=0)), "contradiction_precision": float(precision_score(y_test == 0, structured_pred == 0, zero_division=0)), "contradiction_recall": float(recall_score(y_test == 0, structured_pred == 0, zero_division=0)), "confusion_matrix": confusion_matrix(y_test, structured_pred).tolist(), "labels": labels}
    joblib.dump(structured_model, checkpoint_dir / "integrity_structured_random_forest_v1.joblib")

    rule_pred_labels = [rule_label(row["text"]) for row in test]
    rule_pred = np.asarray([labels.index(label) for label in rule_pred_labels])
    report["models"]["deterministic_rules"] = {"macro_f1": float(f1_score(y_test, rule_pred, average="macro", zero_division=0)), "contradiction_precision": float(precision_score(y_test == 0, rule_pred == 0, zero_division=0)), "contradiction_recall": float(recall_score(y_test == 0, rule_pred == 0, zero_division=0)), "false_positive_rate": float(sum((predicted == 0 and actual != 0) for predicted, actual in zip(rule_pred, y_test)) / max(sum(actual != 0 for actual in y_test), 1)), "abstention_coverage": float(sum(label == "unknown" for label in rule_pred_labels) / max(len(rule_pred_labels), 1)), "confusion_matrix": confusion_matrix(y_test, rule_pred).tolist(), "labels": labels}
    report["memory_after_bytes"] = rss_bytes()
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--screening", type=Path, required=True)
    parser.add_argument("--integrity", type=Path, required=True)
    parser.add_argument("--checkpoint-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = {"schema_version": "core_ai_development_experiments_v1", "seed": SEED, "environment": {"python": __import__("sys").version, "cpu_count": psutil.cpu_count(logical=True), "total_ram_bytes": psutil.virtual_memory().total, "available_ram_before_bytes": psutil.virtual_memory().available, "gpu_verified": False}, "source_acquisition": {"candidate_matching_synthetic": {"acquired": True, "license": "MIT", "manifest": "evaluation/phase14c4/acquired/candidate_matching/candidate_matching_reference_manifest_v1.json"}, "snli": {"acquired": False, "status": "official endpoint timed out before bytes were received"}, "multi_nli": {"acquired": False, "status": "reviewed but not downloaded; license/domain composition requires separate approval"}, "contradoc": {"acquired": False, "status": "reviewed but not downloaded; non-CV document domains and separate license/provenance handling"}}, "screening": run_screening(args.screening, args.checkpoint_dir / "screening"), "integrity": run_integrity(args.integrity, args.checkpoint_dir / "integrity"), "synthetic_only": True, "independent_evaluation": False, "application_integration": False, "failed_or_blocked_experiments": [{"name": "xgboost_baseline", "status": "blocked", "reason": "xgboost is not installed; no dependency installation was approved"}, {"name": "lightgbm_baseline", "status": "blocked", "reason": "lightgbm is not installed; no dependency installation was approved"}, {"name": "existing_bert_sbert_new_benchmark", "status": "not_run", "reason": "bounded CPU run, low available RAM and unresolved historical training overlap"}], "warnings": ["Metrics are synthetic development measurements, not real-world accuracy.", "Existing BERT/SBERT artifacts were not loaded in this bounded run; no checkpoint was modified.", "No new model was integrated into the application."]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    def json_default(value):
        return value.item() if hasattr(value, "item") else str(value)
    args.output.write_text(json.dumps(result, indent=2, default=json_default) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, default=json_default))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
