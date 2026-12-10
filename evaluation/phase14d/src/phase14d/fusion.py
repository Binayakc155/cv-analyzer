from __future__ import annotations

from typing import Any

from .contracts import FeatureVector


DEFAULT_WEIGHTS = {
    "lexical_similarity": 0.20,
    "semantic_similarity": 0.25,
    "mandatory_skill_coverage": 0.20,
    "preferred_skill_coverage": 0.08,
    "experience_relevance": 0.10,
    "education_relevance": 0.05,
    "certification_relevance": 0.04,
    "project_relevance": 0.04,
    "occupational_relevance": 0.02,
    "evidence_quality": 0.02,
}


def weighted_fusion(vector: FeatureVector, weights: dict[str, float] | None = None) -> tuple[float | None, dict[str, Any]]:
    weights = weights or DEFAULT_WEIGHTS
    usable = [(name, value, weights[name]) for name, value in vector.values.items() if value is not None and name in weights]
    total_weight = sum(weight for _, _, weight in usable)
    if not usable or not total_weight:
        return None, {"available_weight": 0.0, "renormalized": False, "components": vector.values}
    score = sum(float(value) * weight for _, value, weight in usable) / total_weight
    return float(score), {"available_weight": float(total_weight), "renormalized": total_weight < sum(weights.values()), "components": vector.values, "weights": weights}

