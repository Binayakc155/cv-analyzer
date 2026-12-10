from __future__ import annotations

import math
from collections import defaultdict

import numpy as np
from sklearn.metrics import brier_score_loss, f1_score, precision_score, recall_score


def threshold_from_validation(labels: np.ndarray, scores: np.ndarray) -> float:
    candidates = np.linspace(float(np.min(scores)), float(np.max(scores)), 41) if len(scores) else np.asarray([0.5])
    return float(max(((threshold, f1_score(labels, scores >= threshold, average="macro", zero_division=0)) for threshold in candidates), key=lambda pair: pair[1])[0])


def classification_metrics(labels: np.ndarray, scores: np.ndarray, threshold: float) -> dict:
    predicted = (scores >= threshold).astype(int)
    return {
        "macro_f1": float(f1_score(labels, predicted, average="macro", zero_division=0)),
        "precision": float(precision_score(labels, predicted, zero_division=0)),
        "recall": float(recall_score(labels, predicted, zero_division=0)),
        "false_positive_rate": float(((predicted == 1) & (labels == 0)).sum() / max((labels == 0).sum(), 1)),
        "positive_rate": float(predicted.mean()) if len(predicted) else 0.0,
        "threshold": float(threshold),
    }


def ranking_metrics(job_ids: list[str], labels: np.ndarray, scores: np.ndarray, ks: tuple[int, ...] = (5, 10)) -> dict:
    grouped: defaultdict[str, list[tuple[float, int, int]]] = defaultdict(list)
    for index, (job_id, label, score) in enumerate(zip(job_ids, labels.tolist(), scores.tolist())):
        grouped[str(job_id)].append((float(score), int(label), index))
    results: dict[str, list[float]] = {f"ndcg_at_{k}": [] for k in ks}
    results.update({f"recall_at_{k}": [] for k in ks})
    mrr: list[float] = []
    for values in grouped.values():
        ordered = sorted(values, key=lambda item: (-item[0], item[2]))
        ideal = sorted((item[1] for item in values), reverse=True)
        positives = sum(item[1] for item in values)
        first_relevant = next((index + 1 for index, item in enumerate(ordered) if item[1]), None)
        mrr.append(1.0 / first_relevant if first_relevant else 0.0)
        for k in ks:
            top = ordered[:k]
            dcg = sum((2**item[1] - 1) / math.log2(index + 2) for index, item in enumerate(top))
            idcg = sum((2**label - 1) / math.log2(index + 2) for index, label in enumerate(ideal[:k]))
            results[f"ndcg_at_{k}"].append(dcg / idcg if idcg else 0.0)
            results[f"recall_at_{k}"].append(sum(item[1] for item in top) / positives if positives else 0.0)
    return {key: float(np.mean(value)) if value else 0.0 for key, value in results.items()} | {"mrr": float(np.mean(mrr)) if mrr else 0.0, "groups": len(grouped)}


def calibration_metrics(labels: np.ndarray, probabilities: np.ndarray, bins: int = 10) -> dict:
    edges = np.linspace(0.0, 1.0, bins + 1)
    reliability = []
    ece = 0.0
    for lower, upper in zip(edges[:-1], edges[1:]):
        mask = (probabilities >= lower) & ((probabilities < upper) if upper < 1 else (probabilities <= upper))
        if not mask.any():
            continue
        confidence = float(probabilities[mask].mean())
        observed = float(labels[mask].mean())
        weight = float(mask.mean())
        ece += weight * abs(confidence - observed)
        reliability.append({"lower": float(lower), "upper": float(upper), "count": int(mask.sum()), "mean_score": confidence, "observed_rate": observed})
    return {"brier_score": float(brier_score_loss(labels, probabilities)), "expected_calibration_error": float(ece), "reliability_bins": reliability}
