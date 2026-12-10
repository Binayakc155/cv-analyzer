from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import numpy as np
import psutil
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.svm import LinearSVC

LABELS = ["entailment", "contradiction", "neutral"]
PROCESS = psutil.Process()


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def metric(actual: list[str], predicted: list[str]) -> dict:
    matrix = confusion_matrix(actual, predicted, labels=LABELS).tolist()
    return {"labels": LABELS, "macro_f1": float(f1_score(actual, predicted, labels=LABELS, average="macro", zero_division=0)), "contradiction_precision": float(precision_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[1]), "contradiction_recall": float(recall_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[1]), "neutral_precision": float(precision_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[2]), "neutral_recall": float(recall_score(actual, predicted, labels=LABELS, average=None, zero_division=0)[2]), "false_positive_rate": float(((np.asarray(predicted) == "contradiction") & (np.asarray(actual) != "contradiction")).sum() / max((np.asarray(actual) != "contradiction").sum(), 1)), "confusion_matrix": matrix}


def joined(rows: list[dict]) -> list[str]:
    return [row["premise"] + " [SEP] " + row["hypothesis"] for row in rows]


def features(rows: list[dict]) -> np.ndarray:
    negation = re.compile(r"\b(no|not|never|without|denies|didn't|doesn't|lack(?:ed|s)?)\b", re.I)
    scope = re.compile(r"\b(summary|profile|section|team|individual|part[- ]?time|full[- ]?time|professional|production|project|same|different|unclear|without)\b", re.I)
    values = []
    for row in rows:
        premise, hypothesis = row["premise"].lower(), row["hypothesis"].lower()
        p_tokens, h_tokens = set(re.findall(r"[a-z][a-z0-9+#.-]{2,}", premise)), set(re.findall(r"[a-z][a-z0-9+#.-]{2,}", hypothesis))
        p_numbers, h_numbers = re.findall(r"\b(?:19|20)\d{2}|\b\d+(?:\.\d+)?\s*(?:%|percent|years?)?", premise), re.findall(r"\b(?:19|20)\d{2}|\b\d+(?:\.\d+)?\s*(?:%|percent|years?)?", hypothesis)
        values.append([len(premise), len(hypothesis), len(p_tokens & h_tokens) / max(len(h_tokens), 1), len(p_tokens & h_tokens) / max(len(p_tokens), 1), int(bool(negation.search(premise))), int(bool(negation.search(hypothesis))), abs(len(negation.findall(premise)) - len(negation.findall(hypothesis))), len(p_numbers), len(h_numbers), int(bool(set(p_numbers) != set(h_numbers) and p_numbers and h_numbers)), len(scope.findall(premise)), len(scope.findall(hypothesis)), int(bool(re.search(r"\b(?:no|without|missing|not provided|unspecified)\b", premise))), int(bool(re.search(r"\b(?:same|consistent|agree|chronological|verified)\b", hypothesis))), len(premise.split()), len(hypothesis.split())])
    return np.asarray(values, dtype=np.float32)


def evaluate_model(model_name: str, model, x_train, y_train, val_rows, challenge_rows, vectorizer=None) -> dict:
    started = time.perf_counter(); model.fit(x_train, y_train); train_seconds = time.perf_counter() - started
    val_x = vectorizer.transform(joined(val_rows)) if vectorizer else features(val_rows)
    challenge_x = vectorizer.transform(joined(challenge_rows)) if vectorizer else features(challenge_rows)
    val_pred = model.predict(val_x).tolist(); challenge_pred = model.predict(challenge_x).tolist()
    return {"training_seconds": round(train_seconds, 6), "validation": metric([row["label"] for row in val_rows], val_pred), "final_challenge": metric([row["expected_label"] for row in challenge_rows], challenge_pred), "final_challenge_predictions": [{"claim_pair_id": row["claim_pair_id"], "expected": row["expected_label"], "predicted": pred} for row, pred in zip(challenge_rows, challenge_pred)]}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--base", type=Path, required=True); parser.add_argument("--augmented", type=Path, required=True); parser.add_argument("--challenge", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); parser.add_argument("--sbert", type=Path, default=None); args = parser.parse_args()
    base = load(args.base); augmented = load(args.augmented); challenge = load(args.challenge)
    train = [row for row in base if row["split"] == "train"] + [row for row in augmented if row["split"] == "train"]
    val = [row for row in base if row["split"] == "validation"] + [row for row in augmented if row["split"] == "validation"]
    y_train = [row["label"] for row in train]
    result = {"schema_version": "phase14f2_baseline_components_v1", "training_data": {"base_train": sum(row["split"] == "train" for row in base), "augmented_train": sum(row["split"] == "train" for row in augmented), "base_validation": sum(row["split"] == "validation" for row in base), "augmented_validation": sum(row["split"] == "validation" for row in augmented), "final_challenge": len(challenge), "test_split_used_for_selection": False}, "models": {}, "synthetic_only": True, "evaluation_eligible": False}
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=50000, sublinear_tf=True)
    x_train = vectorizer.fit_transform(joined(train)); rss_before = PROCESS.memory_info().rss
    result["models"]["tfidf_logistic_regression"] = evaluate_model("tfidf_logistic_regression", LogisticRegression(max_iter=300, class_weight="balanced", random_state=142), x_train, y_train, val, challenge, vectorizer)
    result["models"]["tfidf_linear_svm"] = evaluate_model("tfidf_linear_svm", LinearSVC(class_weight="balanced", random_state=142), x_train, y_train, val, challenge, vectorizer)
    x_structured = features(train)
    result["models"]["structured_random_forest"] = evaluate_model("structured_random_forest", RandomForestClassifier(n_estimators=160, max_depth=12, class_weight="balanced", random_state=142, n_jobs=2), x_structured, y_train, val, challenge)
    result["models"]["structured_histogram_gradient_boosting"] = evaluate_model("structured_histogram_gradient_boosting", HistGradientBoostingClassifier(max_iter=120, max_leaf_nodes=20, random_state=142), x_structured, y_train, val, challenge)
    if args.sbert and args.sbert.exists():
        try:
            from sentence_transformers import SentenceTransformer
            started = time.perf_counter(); encoder = SentenceTransformer(str(args.sbert), device="cpu", local_files_only=True); encoder.max_seq_length = 128
            train_embeddings = encoder.encode(joined(train), batch_size=16, show_progress_bar=False, convert_to_numpy=True, normalize_embeddings=True)
            val_embeddings = encoder.encode(joined(val), batch_size=16, show_progress_bar=False, convert_to_numpy=True, normalize_embeddings=True)
            challenge_embeddings = encoder.encode([row["premise"] + " [SEP] " + row["hypothesis"] for row in challenge], batch_size=16, show_progress_bar=False, convert_to_numpy=True, normalize_embeddings=True)
            semantic = LogisticRegression(max_iter=300, class_weight="balanced", random_state=142); semantic.fit(train_embeddings, y_train)
            val_pred = semantic.predict(val_embeddings).tolist(); challenge_pred = semantic.predict(challenge_embeddings).tolist()
            result["models"]["frozen_sbert_embedding_logistic"] = {"training_seconds": round(time.perf_counter() - started, 6), "validation": metric([row["label"] for row in val], val_pred), "final_challenge": metric([row["expected_label"] for row in challenge], challenge_pred), "embedding_model": str(args.sbert), "embedding_dimension": int(train_embeddings.shape[1])}
            del encoder
        except Exception as exc:
            result["models"]["frozen_sbert_embedding_logistic"] = {"status": "failed", "error_type": type(exc).__name__, "error": str(exc)}
    result["resource_observation"] = {"rss_before_bytes": rss_before, "rss_after_bytes": PROCESS.memory_info().rss, "rss_delta_bytes": PROCESS.memory_info().rss - rss_before, "cpu_only": True}
    result["warnings"] = ["All labels are synthetic development labels.", "The final challenge is untouched by training and threshold selection.", "Scores are not fraud probabilities or hiring decisions."]
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8"); print(json.dumps(result, indent=2)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
