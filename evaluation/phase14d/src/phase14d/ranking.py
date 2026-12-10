from __future__ import annotations

import math
from collections import defaultdict
from typing import Iterable

from .contracts import ScreeningResult


def rank_results(results: Iterable[ScreeningResult], top_k: int | None = None) -> list[ScreeningResult]:
    ordered = sorted(results, key=lambda item: (item.score is not None, item.score or -1.0), reverse=True)
    output: list[ScreeningResult] = []
    for index, result in enumerate(ordered[:top_k] if top_k else ordered, start=1):
        result.rank = index if result.score is not None else None
        result.status = "evidence_review" if result.review_required else "experimental_ranked"
        output.append(result)
    return output


def ndcg_at_k(groups: dict[str, list[tuple[float | None, int]]], k: int = 10) -> float:
    scores = []
    for values in groups.values():
        ranked = sorted(values, key=lambda x: x[0] if x[0] is not None else -1.0, reverse=True)[:k]
        ideal = sorted((label for _, label in values), reverse=True)[:k]
        dcg = sum((2 ** label - 1) / math.log2(i + 2) for i, (_, label) in enumerate(ranked))
        idcg = sum((2 ** label - 1) / math.log2(i + 2) for i, label in enumerate(ideal))
        scores.append(dcg / idcg if idcg else 0.0)
    return sum(scores) / len(scores) if scores else 0.0


def recall_at_k(groups: dict[str, list[tuple[float | None, int]]], k: int = 5) -> float:
    values = []
    for items in groups.values():
        ranked = sorted(items, key=lambda x: x[0] if x[0] is not None else -1.0, reverse=True)[:k]
        positives = sum(label for _, label in items)
        values.append(sum(label for _, label in ranked) / positives if positives else 0.0)
    return sum(values) / len(values) if values else 0.0

