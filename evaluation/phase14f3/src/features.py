from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


FEATURE_NAMES = (
    "lexical_similarity",
    "frozen_sbert_similarity",
    "finetuned_sbert_similarity",
    "mandatory_skill_coverage",
    "preferred_skill_coverage",
    "experience_relevance",
    "education_relevance",
    "certification_relevance",
    "project_relevance",
    "role_title_relevance",
    "missing_mandatory_rate",
    "negation_indicator",
    "aspiration_indicator",
    "familiarity_indicator",
    "keyword_stuffing_indicator",
    "evidence_length_signal",
    "missing_evidence_rate",
)


def normalize(value: str) -> str:
    return re.sub(r"\s+", " ", str(value).strip().lower())


def words(value: str) -> set[str]:
    return set(re.findall(r"[a-z][a-z0-9+#.-]{2,}", normalize(value)))


def redact_identity(text: str) -> str:
    lines = []
    for line in str(text).splitlines():
        if re.match(r"\s*(name|pronouns?|location|address|nationality|date of birth)\s*:", line, re.I):
            continue
        lines.append(line)
    return "\n".join(lines)


@dataclass
class EmbeddingLookup:
    vectors: np.ndarray
    texts: list[str]

    @classmethod
    def load(cls, index_path: Path, npz_path: Path) -> "EmbeddingLookup":
        import json

        return cls(np.load(npz_path)["vectors"], json.loads(index_path.read_text(encoding="utf-8"))["texts"])

    def get(self, text: str) -> np.ndarray:
        try:
            return self.vectors[self.texts.index(text)]
        except ValueError:
            raise KeyError("text was not present in the embedding cache")


class ScreeningFeatureBuilder:
    """Builds only inference-available features; labels and construction metadata are never read."""

    def __init__(self, train_rows: list[dict], frozen: EmbeddingLookup, finetuned: EmbeddingLookup):
        self.frozen = frozen
        self.finetuned = finetuned
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=50000, sublinear_tf=True)
        texts = [str(row.get("resume_text") or "") for row in train_rows] + [str(row.get("job_text") or "") for row in train_rows]
        self.vectorizer.fit(texts)

    @staticmethod
    def _coverage(have: set[str], required: Iterable[str]) -> float | None:
        needed = {normalize(v) for v in required if normalize(v)}
        return None if not needed else len(have & needed) / len(needed)

    @staticmethod
    def _education(candidate: str | None, required: str | None) -> float | None:
        if not candidate or not required:
            return None
        levels = {"high school": 0, "ba": 1, "bsc": 1, "bachelor": 1, "msc": 2, "mba": 2, "master": 2, "phd": 3}
        left, right = levels.get(normalize(candidate)), levels.get(normalize(required))
        return None if left is None or right is None else float(left >= right)

    def build(self, rows: list[dict], *, redact: bool = False) -> tuple[np.ndarray, list[str], list[dict[str, float | None]]]:
        resumes = [redact_identity(str(row.get("resume_text") or "")) if redact else str(row.get("resume_text") or "") for row in rows]
        jobs = [str(row.get("job_text") or "") for row in rows]
        lexical = cosine_similarity(self.vectorizer.transform(resumes), self.vectorizer.transform(jobs)).diagonal()
        output: list[dict[str, float | None]] = []
        for index, row in enumerate(rows):
            resume, job = resumes[index], jobs[index]
            resume_tokens, job_tokens = words(resume), words(job)
            have = {normalize(value) for value in row.get("resume_skills") or []}
            mandatory = {normalize(value) for value in row.get("mandatory_skills") or []}
            preferred = {normalize(value) for value in row.get("preferred_skills") or []}
            frozen_similarity = float(np.dot(self.frozen.get(resume), self.frozen.get(job)))
            finetuned_similarity = float(np.dot(self.finetuned.get(resume), self.finetuned.get(job)))
            role_tokens = words(str(row.get("role") or ""))
            title_tokens = words(str(row.get("job_title") or ""))
            text_lower = normalize(resume)
            required_years, years = row.get("required_years"), row.get("years_experience")
            experience = None if required_years is None or years is None else min(float(years) / max(float(required_years), 1.0), 1.0)
            missing_rate = None if not mandatory else len(mandatory - have) / len(mandatory)
            values: dict[str, float | None] = {
                "lexical_similarity": float(lexical[index]),
                "frozen_sbert_similarity": frozen_similarity,
                "finetuned_sbert_similarity": finetuned_similarity,
                "mandatory_skill_coverage": self._coverage(have, mandatory),
                "preferred_skill_coverage": self._coverage(have, preferred),
                "experience_relevance": experience,
                "education_relevance": self._education(row.get("education"), row.get("required_education")),
                "certification_relevance": self._coverage({normalize(v) for v in row.get("certifications") or []}, row.get("required_certifications") or row.get("certifications_required") or []),
                "project_relevance": self._coverage({normalize(v) for v in row.get("projects") or []}, row.get("projects_required") or []),
                "role_title_relevance": None if not role_tokens or not title_tokens else len(role_tokens & title_tokens) / len(role_tokens | title_tokens),
                "missing_mandatory_rate": missing_rate,
                "negation_indicator": float(bool(re.search(r"\b(no|not|never|without|did not|does not|didn't|doesn't)\b", text_lower))),
                "aspiration_indicator": float(bool(re.search(r"\b(learning|aspirational|hope to|want to|studying|currently learning)\b", text_lower))),
                "familiarity_indicator": float(bool(re.search(r"\b(familiar with|exposure to|read about|workshop)\b", text_lower))),
                "keyword_stuffing_indicator": float(len(resume_tokens) > 0 and len(job_tokens & resume_tokens) / len(resume_tokens) > 0.35),
                "evidence_length_signal": min(len(resume) / 1200.0, 1.0),
            }
            values["missing_evidence_rate"] = sum(values.get(name) is None for name in ("mandatory_skill_coverage", "preferred_skill_coverage", "experience_relevance", "education_relevance", "certification_relevance", "project_relevance", "role_title_relevance")) / 7.0
            output.append(values)
        return np.asarray([[float(values.get(name) if values.get(name) is not None else 0.0) for name in FEATURE_NAMES] for values in output], dtype="float32"), list(FEATURE_NAMES), output
