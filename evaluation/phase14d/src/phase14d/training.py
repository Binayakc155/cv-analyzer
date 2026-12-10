from __future__ import annotations

from pathlib import Path

import joblib
from sklearn.linear_model import LogisticRegression


def train_logistic_checkpoint(features, labels, destination: Path) -> dict:
    """Train an isolated research checkpoint; caller owns split and provenance."""
    model = LogisticRegression(max_iter=250, random_state=1404, solver="lbfgs")
    model.fit(features, labels)
    destination.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, destination)
    return {"path": str(destination).replace("\\", "/"), "model": "logistic_regression", "research_only": True}

