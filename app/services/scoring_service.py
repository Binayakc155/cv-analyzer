from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _module():
    path = ROOT / "models/matching_score_v1/scoring.py"
    spec = importlib.util.spec_from_file_location("phase12g_scoring", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Scoring artifact is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def score_match(resume_skills: list[dict], requirements: list[dict], *, cosine: float | None, context: float | None, unresolved_jd: int = 0) -> dict:
    return _module().score(resume_skills, requirements, cosine=cosine, context=context, unresolved_jd=unresolved_jd)
