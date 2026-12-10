from __future__ import annotations

import numpy as np
from sklearn.metrics import f1_score


def select_validation_threshold(labels, scores, grid=None) -> float:
    """Select a threshold on validation data only; never call this on test labels."""
    grid = grid if grid is not None else np.linspace(0.05, 0.95, 19)
    return float(max(((float(value), f1_score(labels, scores >= value, average="macro", zero_division=0)) for value in grid), key=lambda item: item[1])[0])


def calibration_record(labels, scores, threshold: float) -> dict:
    return {
        "threshold": float(threshold),
        "calibration_status": "synthetic_validation_only",
        "test_probability_interpretation": False,
        "abstention_policy": "retain review_required when evidence is missing, contradictory or unavailable",
        "positive_rate_at_threshold": float(np.mean(np.asarray(scores) >= threshold)),
    }

