from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


FEATURE_NAMES = (
    "lexical_similarity",
    "semantic_similarity",
    "mandatory_skill_coverage",
    "preferred_skill_coverage",
    "experience_relevance",
    "education_relevance",
    "certification_relevance",
    "project_relevance",
    "occupational_relevance",
    "evidence_quality",
    "ambiguity_indicator",
)


@dataclass(frozen=True)
class StructuredResume:
    candidate_id: str
    text: str
    skills: tuple[str, ...] = ()
    years_experience: float | None = None
    education: str | None = None
    certifications: tuple[str, ...] = ()
    projects: tuple[str, ...] = ()
    role: str | None = None
    evidence: tuple[dict[str, Any], ...] = ()


@dataclass(frozen=True)
class StructuredJob:
    job_id: str
    text: str
    mandatory_skills: tuple[str, ...] = ()
    preferred_skills: tuple[str, ...] = ()
    required_years: float | None = None
    required_education: str | None = None
    certifications: tuple[str, ...] = ()
    projects: tuple[str, ...] = ()
    title: str | None = None


@dataclass
class FeatureVector:
    values: dict[str, float | None]
    available: tuple[str, ...]
    missing: tuple[str, ...]
    review_required: bool = True

    def as_list(self) -> list[float]:
        return [float(self.values.get(name) or 0.0) for name in FEATURE_NAMES]


def _finite(value: Any) -> bool:
    try:
        return value is not None and float(value) == float(value)
    except (TypeError, ValueError):
        return False


def validate_feature_vector(vector: FeatureVector) -> None:
    if set(vector.available) & set(vector.missing):
        raise ValueError("feature cannot be both available and missing")
    for name, value in vector.values.items():
        if name not in FEATURE_NAMES:
            raise ValueError(f"unknown feature: {name}")
        if value is not None and not _finite(value):
            raise ValueError(f"non-finite feature: {name}")
        if value is not None and not 0.0 <= float(value) <= 1.0:
            raise ValueError(f"feature outside [0,1]: {name}")


@dataclass
class ScreeningResult:
    candidate_id: str
    job_id: str
    score: float | None
    rank: int | None
    status: str
    components: dict[str, float | None]
    matched: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    uncertain: list[str] = field(default_factory=list)
    evidence: list[dict[str, Any]] = field(default_factory=list)
    provenance: dict[str, Any] = field(default_factory=dict)
    review_required: bool = True
    abstention_reason: str | None = None

