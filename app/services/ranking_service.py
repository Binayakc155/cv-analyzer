from __future__ import annotations

import importlib.util
import time
from pathlib import Path
from threading import BoundedSemaphore

import psutil

from app.ml.loader import LazyModelLoader

ROOT = Path(__file__).resolve().parents[2]
_loader = LazyModelLoader()
_slots = BoundedSemaphore(1)


def _factory():
    path = ROOT / "models/ranking_engine_v1/ranking_engine.py"
    spec = importlib.util.spec_from_file_location("phase12g_ranking_engine", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Ranking artifact is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.RankingEngine(ROOT, model="neural_pointwise")


def rank_candidates(job_text: str, candidates: list[dict], top_k: int = 50, confirmed_requirements: list[dict] | None = None) -> dict:
    if not 1 <= top_k <= 50:
        raise ValueError("top_k must be between 1 and 50")
    started = time.perf_counter()
    before = psutil.Process().memory_info().rss / (1024 * 1024)
    with _slots:
        result = _loader.get("ranking_engine_v1_neural_pointwise", _factory).rank(job_text, candidates, top_k=top_k, confirmed_requirements=confirmed_requirements)
    after = psutil.Process().memory_info().rss / (1024 * 1024)
    result["timing"] = {"total_seconds": round(time.perf_counter() - started, 4), "rss_before_mb": round(before, 2), "rss_after_mb": round(after, 2), "rss_delta_mb": round(after - before, 2)}
    result["model_provenance"] = {"ranker": "models/ranking_v1/neural_pointwise.joblib", "calibrator": "models/ranking_final_v1/neural_pointwise_calibrator.joblib", "encoder": "models/matching_sbert_v1/finetuned_encoder", "retrieval": "faiss.IndexFlatIP", "device": "cpu"}
    return result
