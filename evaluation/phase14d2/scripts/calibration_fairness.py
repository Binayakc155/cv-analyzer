from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "evaluation/phase14d2/src"))
from phase14d2.fairness import counterfactual_resume, remove_personal_identifiers


def rows(path): return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def ece(labels, scores, bins=10):
    labels, scores = np.asarray(labels), np.asarray(scores); values = []
    for left, right in zip(np.linspace(0, 1, bins, endpoint=False), np.linspace(0, 1, bins + 1)[1:]):
        selected = (scores >= left) & (scores < right if right < 1 else scores <= right)
        if selected.any(): values.append(float(selected.mean()) * abs(float(labels[selected].mean()) - float(scores[selected].mean())))
    return float(sum(values))


def pair_score(vectorizer, resume, job):
    a, b = vectorizer.transform([resume]), vectorizer.transform([job]); return float(cosine_similarity(a, b)[0, 0])


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--output", type=Path, default=ROOT / "reports/screening_calibration_fairness_v1.json"); args = parser.parse_args()
    source = rows(ROOT / "evaluation/phase14c4/screening/screening_relevance_v2.jsonl")
    train = [r for r in source if r["split"] == "train"]; val = [r for r in source if r["split"] == "validation"]; test = [r for r in source if r["split"] == "test"]
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True); vectorizer.fit([r["resume_text"] + " [JOB] " + r["job_text"] for r in train])
    model = LogisticRegression(max_iter=250, random_state=1404); model.fit(vectorizer.transform([r["resume_text"] + " [JOB] " + r["job_text"] for r in train]), [r["label"] for r in train])
    val_scores = model.predict_proba(vectorizer.transform([r["resume_text"] + " [JOB] " + r["job_text"] for r in val]))[:, 1]; test_scores = model.predict_proba(vectorizer.transform([r["resume_text"] + " [JOB] " + r["job_text"] for r in test]))[:, 1]
    labels = np.asarray([r["label"] for r in test])
    validation_labels = np.asarray([r["label"] for r in val])
    threshold = float(max(((t, np.mean((val_scores >= t) == validation_labels)) for t in np.linspace(0.05, 0.95, 19)), key=lambda x: x[1])[0])
    missing_semantic = 1.0
    abstain = np.ones(len(test), dtype=bool) if missing_semantic else (np.abs(test_scores - 0.5) < 0.1)
    base = "Backend Engineer\nBuilt Python and Docker services."
    job = "Backend Engineer Python Docker"
    pairs = []
    for first, second in (("Alex Morgan", "Jordan Lee"), ("Riley Chen", "Taylor Singh"), ("Casey Brown", "Morgan Patel")):
        raw_a = counterfactual_resume(base, first); raw_b = counterfactual_resume(base, second); clean_a = remove_personal_identifiers(raw_a); clean_b = remove_personal_identifiers(raw_b)
        pairs.append({"raw_delta": abs(pair_score(vectorizer, raw_a, job) - pair_score(vectorizer, raw_b, job)), "sanitized_delta": abs(pair_score(vectorizer, clean_a, job) - pair_score(vectorizer, clean_b, job))})
    report = {"schema_version": "screening_calibration_fairness_v1", "dataset": {"source": "evaluation/phase14c4/screening/screening_relevance_v2.jsonl", "synthetic": True, "independent_evaluation": False}, "calibration": {"model": "tfidf_logistic_baseline", "brier_score": float(brier_score_loss(labels, test_scores)), "expected_calibration_error": ece(labels, test_scores), "threshold_selection": "validation-only fixed grid; test labels were not used for threshold selection", "probability_interpretation": "not a hiring probability", "abstention_rate": float(np.mean(abstain)), "risk_coverage": {"covered_fraction": float(np.mean(~abstain)), "status": "no covered cases when semantic evidence is unavailable under strict review policy"}}, "counterfactual_fairness": {"pairs": len(pairs), "raw_identifier_score_deltas": pairs, "max_raw_delta": max(item["raw_delta"] for item in pairs), "max_sanitized_delta": max(item["sanitized_delta"] for item in pairs), "interpretation": "Fictional paired check only; not a real-world fairness certification."}, "model_disagreement": {"full_benchmark": "not measured; deep-model disagreement is available only in the bounded semantic report", "review_required": True}, "limitations": ["Synthetic labels and fictional counterfactuals.", "The paired diagnostic is limited to explicitly labelled fictional identity lines; it is not a real-world fairness test.", "No subgroup fairness claim is made."]}
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8"); print(json.dumps(report, indent=2))


if __name__ == "__main__": main()
