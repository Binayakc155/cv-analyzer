from __future__ import annotations

import importlib.util
import time
import uuid
from pathlib import Path
from threading import BoundedSemaphore

import psutil

from app.ml.loader import LazyModelLoader
from app.ml.registry import ModelRegistry

ROOT = Path(__file__).resolve().parents[2]
_registry = ModelRegistry()
_loader = LazyModelLoader()
_slots = BoundedSemaphore(1)


def _engine_factory():
    path = _registry.resolve("models/recommendation_final_v1/recommendation.py")
    spec = importlib.util.spec_from_file_location("cv_analyzer_recommendation_runtime", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Recommendation engine is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.RecommendationEngine(ROOT, device="cpu")


def get_engine():
    return _loader.get("recommendation_final_v1", _engine_factory)


def generate_recommendations(resume_text: str, jobs: list[dict], top_k: int) -> dict:
    if not resume_text.strip():
        raise ValueError("Resume text is empty")
    if not jobs:
        return {"run_id": uuid.uuid4(), "jobs": [], "catalog_version": "empty", "review_required": True, "prototype_only": True, "timing": {"total_seconds": 0.0}}
    started = time.perf_counter()
    rss_before = psutil.Process().memory_info().rss / (1024 * 1024)
    engine_jobs = [{"job_id": str(job["job_id"]), "jd": job["description"]} for job in jobs]
    with _slots:
        engine = get_engine()
        prepare_started = time.perf_counter()
        engine.prepare(engine_jobs)
        catalog_seconds = time.perf_counter() - prepare_started
        result = engine.recommend(resume_text, top_k=top_k)
    by_id = {str(job["job_id"]): job for job in jobs}
    rows = []
    for rank, item in enumerate(result["jobs"], 1):
        job = by_id[str(item["job_id"])]
        matched = set(item.get("matched_skill_ids", []))
        required = {row["skill_key"]: row for row in job.get("skills", []) if row["requirement_type"] in {"mandatory", "preferred"}}
        mandatory = sorted(key for key, row in required.items() if row["requirement_type"] == "mandatory" and key in matched)
        preferred = sorted(key for key, row in required.items() if row["requirement_type"] == "preferred" and key in matched)
        missing = sorted(key for key, row in required.items() if key not in matched)
        item.update({
            "rank": rank,
            "title": job["title"],
            "employer_id": str(job["employer_id"]),
            "location": job.get("location"),
            "employment_type": job.get("employment_type"),
            "job_version": job["content_version"],
            "matched_mandatory_skills": mandatory,
            "matched_preferred_skills": preferred,
            "missing_or_unconfirmed_requirements": missing,
            "evidence_review_required": True,
            "explanation": "This is a prototype relevance signal based on resume text and published job text; skills require verification and the score is not a hiring probability.",
        })
        rows.append(item)
    return {
        "run_id": uuid.uuid4(),
        "jobs": rows,
        "low_score_warning": result.get("low_score_warning", False),
        "warning_threshold": 0.8713104724884033,
        "catalog_version": f"published_jobs:{len(jobs)}",
        "model_version": "recommendation_hybrid_v1_tuned_fusion",
        "model_provenance": {"engine": "models/recommendation_final_v1/recommendation.py", "config": "models/recommendation_hybrid_v1/config.json", "semantic_model": "models/matching_sbert_v1/frozen_encoder", "device": "cpu", "weights": {"weighted_skill": 0.25, "rescaled_frozen_sbert": 0.75}},
        "review_required": True,
        "prototype_only": True,
        "timing": {"catalog_and_index_seconds": round(catalog_seconds, 4), "total_seconds": round(time.perf_counter() - started, 4), "rss_before_mb": round(rss_before, 2), "rss_after_mb": round(psutil.Process().memory_info().rss / (1024 * 1024), 2)},
    }
