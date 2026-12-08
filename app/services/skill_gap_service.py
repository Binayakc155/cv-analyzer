from __future__ import annotations

import importlib.util
import time
from pathlib import Path
from threading import BoundedSemaphore

import psutil

from app.ml.loader import LazyModelLoader
from app.ml.registry import ModelRegistry

ROOT = Path(__file__).resolve().parents[2]
_registry = ModelRegistry()
_loader = LazyModelLoader()
_slots = BoundedSemaphore(1)


def _load_engine():
    path = _registry.resolve("models/skill_gap_hybrid_v3/skill_gap.py")
    spec = importlib.util.spec_from_file_location("cv_analyzer_skill_gap_runtime", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Skill-gap engine is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.HybridGap(ROOT, device="cpu")


def get_engine():
    return _loader.get("skill_gap_hybrid_v3", _load_engine)


def analyze_skill_gap(resume_text: str, job_text: str) -> dict:
    if not resume_text.strip() or not job_text.strip():
        raise ValueError("Resume and job description must be non-empty")
    started = time.perf_counter()
    before = psutil.Process().memory_info().rss / (1024 * 1024)
    with _slots:
        engine = get_engine()
        result = engine.analyze(resume_text, job_text, mode="bert")
    result["model_version"] = "skill_gap_hybrid_v3_bert"
    result["model_provenance"] = {
        "engine": "models/skill_gap_hybrid_v3/skill_gap.py",
        "possession_model": "models/skill_gap_context_v1/possession/best_model",
        "requirement_model": "models/skill_gap_context_v1/requirement/best_model",
        "device": "cpu",
        "config": "models/skill_gap_hybrid_v3/config.json",
        "qualified": False,
    }
    result["timing"] = {
        "total_seconds": round(time.perf_counter() - started, 4),
        "rss_before_mb": round(before, 2),
        "rss_after_mb": round(psutil.Process().memory_info().rss / (1024 * 1024), 2),
    }
    result["prototype_only"] = True
    result["qualified"] = False
    return result


def validate_roadmap_graph() -> dict:
    path = _registry.resolve("models/skill_development_v1/roadmap.py")
    spec = importlib.util.spec_from_file_location("cv_analyzer_roadmap_runtime", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Roadmap engine is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(name: str) -> None:
        if name in visiting:
            raise ValueError("Cycle in knowledge graph")
        if name in visited:
            return
        visiting.add(name)
        for dep in module.GRAPH[name][0]:
            visit(dep)
        visiting.remove(name)
        visited.add(name)

    for name in module.GRAPH:
        visit(name)
    return {"module": "models/skill_development_v1/roadmap.py", "knowledge_graph_version": "skill_development_v1", "skill_count": len(module.GRAPH), "edge_count": sum(len(v[0]) for v in module.GRAPH.values()), "cycle_free": True}


def generate_roadmap(gap: dict, confirmations: list[dict]) -> dict:
    path = _registry.resolve("models/skill_development_v1/roadmap.py")
    spec = importlib.util.spec_from_file_location("cv_analyzer_roadmap_runtime_generate", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Roadmap engine is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    confirmed_gaps = [row["canonical_name"] for row in confirmations if row["decision"] == "confirm_learning_need"]
    confirmed_skills = [row["canonical_name"] for row in confirmations if row["decision"] == "already_possessed"]
    result = module.roadmap(gap, confirmed_gaps=confirmed_gaps, confirmed_skills=confirmed_skills)
    for index, item in enumerate(result.get("learning_sequence", []), 1):
        item["item_id"] = f"stage-{index}-{item['skill'].casefold().replace(' ', '-') }"
        item["progress_status"] = "not_started"
        item["candidate_reported"] = False
    result["knowledge_graph"] = validate_roadmap_graph()
    result["confirmed_learning_needs"] = confirmed_gaps
    result["confirmed_possessed_skills"] = confirmed_skills
    result["model_version"] = "skill_development_v1"
    result["knowledge_graph_version"] = "skill_development_v1"
    result["review_required"] = True
    result["prototype_only"] = True
    return result
