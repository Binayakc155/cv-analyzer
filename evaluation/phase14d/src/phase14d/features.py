from __future__ import annotations

import re
from typing import Iterable

import numpy as np

from .contracts import FeatureVector, StructuredJob, StructuredResume, validate_feature_vector


EDUCATION_ORDER = {"high school": 0, "ba": 1, "bsc": 1, "bachelor": 1, "msc": 2, "mba": 2, "master": 2, "phd": 3}


def _norm(values: Iterable[str]) -> set[str]:
    return {re.sub(r"\s+", " ", str(value).strip().lower()) for value in values if str(value).strip()}


def _coverage(have: set[str], need: set[str]) -> float | None:
    return None if not need else len(have & need) / len(need)


def _token_overlap(left: str, right: str) -> float | None:
    a = set(re.findall(r"[a-z0-9+#.]+", left.lower()))
    b = set(re.findall(r"[a-z0-9+#.]+", right.lower()))
    return None if not a or not b else len(a & b) / max(len(a | b), 1)


def extract_features(resume: StructuredResume, job: StructuredJob, lexical_similarity: float | None, semantic_similarity: float | None = None) -> FeatureVector:
    have = _norm(resume.skills)
    mandatory = _norm(job.mandatory_skills)
    preferred = _norm(job.preferred_skills)
    values: dict[str, float | None] = {
        "lexical_similarity": None if lexical_similarity is None else min(max(float(lexical_similarity), 0.0), 1.0),
        "semantic_similarity": semantic_similarity,
        "mandatory_skill_coverage": _coverage(have, mandatory),
        "preferred_skill_coverage": _coverage(have, preferred),
        "experience_relevance": None if resume.years_experience is None or job.required_years is None else min(resume.years_experience / max(job.required_years, 1.0), 1.0),
        "education_relevance": None,
        "certification_relevance": _coverage(_norm(resume.certifications), _norm(job.certifications)),
        "project_relevance": _token_overlap(" ".join(resume.projects), " ".join(job.projects)) if resume.projects and job.projects else None,
        "occupational_relevance": _token_overlap(resume.role or "", job.title or ""),
        "evidence_quality": None if not resume.evidence else min(len(resume.evidence) / 5.0, 1.0),
        "ambiguity_indicator": None,
    }
    if resume.education and job.required_education:
        left = EDUCATION_ORDER.get(resume.education.lower())
        right = EDUCATION_ORDER.get(job.required_education.lower())
        values["education_relevance"] = None if left is None or right is None else float(left >= right)
    values["ambiguity_indicator"] = 1.0 if any("unknown" in str(item).lower() or "ambiguous" in str(item).lower() for item in resume.evidence) else 0.0
    available = tuple(name for name, value in values.items() if value is not None)
    missing = tuple(name for name, value in values.items() if value is None)
    result = FeatureVector(values, available, missing, review_required=True)
    validate_feature_vector(result)
    return result


def as_matrix(vectors: list[FeatureVector]) -> np.ndarray:
    return np.asarray([vector.as_list() for vector in vectors], dtype=np.float32)
