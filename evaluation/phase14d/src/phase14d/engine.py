from __future__ import annotations

import time
from typing import Any

from .contracts import ScreeningResult, StructuredJob, StructuredResume
from .features import extract_features
from .fusion import weighted_fusion
from .ranking import rank_results
from .retrieval import OptionalLocalSBERT, TfidfRetriever


class AdvancedScreeningEngineV2:
    """Unified research pipeline; intentionally not imported by the FastAPI app."""

    version = "advanced_screening_engine_v2"
    feature_version = "screening_features_v2"

    def __init__(self, semantic_model_path: str | None = None):
        self.retriever = TfidfRetriever()
        self.semantic = OptionalLocalSBERT(semantic_model_path) if semantic_model_path else None

    def analyze_resume(self, row: dict[str, Any]) -> StructuredResume:
        return StructuredResume(str(row.get("candidate_id") or row.get("candidate_group_id")), str(row.get("resume_text") or row.get("text") or ""), tuple(row.get("resume_skills") or row.get("skills") or ()), float(row["years_experience"]) if row.get("years_experience") is not None else None, row.get("education"), tuple(row.get("certifications") or ()), tuple(row.get("projects") or ()), row.get("role"), tuple(row.get("evidence") or ()))

    def analyze_job(self, row: dict[str, Any]) -> StructuredJob:
        return StructuredJob(str(row.get("job_id") or row.get("job_group_id")), str(row.get("job_text") or ""), tuple(row.get("mandatory_skills") or ()), tuple(row.get("preferred_skills") or ()), float(row["required_years"]) if row.get("required_years") is not None else None, row.get("required_education"), tuple(row.get("certifications") or ()), tuple(row.get("projects") or ()), row.get("job_title"))

    def fit_retriever(self, candidates: list[dict[str, Any]]) -> None:
        self.retriever.fit(candidates)

    def score_candidate(self, resume: StructuredResume, job: StructuredJob, *, label: int | None = None) -> ScreeningResult:
        started = time.perf_counter()
        lexical = self._lexical(resume.text, job.text)
        semantic = self.semantic.similarity(resume.text, job.text) if self.semantic else None
        vector = extract_features(resume, job, lexical, semantic)
        score, fusion = weighted_fusion(vector)
        matched = sorted(set(resume.skills) & (set(job.mandatory_skills) | set(job.preferred_skills)))
        missing = sorted(set(job.mandatory_skills) - set(resume.skills))
        reason = None if score is not None else "no comparable evidence available"
        return ScreeningResult(resume.candidate_id, job.job_id, score, None, "evidence_review", vector.values, matched, missing, [], list(resume.evidence), {"engine_version": self.version, "feature_version": self.feature_version, "fusion": fusion, "label_for_evaluation_only": label, "elapsed_seconds": round(time.perf_counter() - started, 6)}, True, reason)

    def rank_candidates(self, candidates: list[dict[str, Any]], job: dict[str, Any], top_k: int | None = None) -> list[ScreeningResult]:
        job_view = self.analyze_job(job)
        results = [self.score_candidate(self.analyze_resume(row), job_view, label=row.get("label")) for row in candidates]
        return rank_results(results, top_k)

    def retrieve_candidates(self, candidates: list[dict[str, Any]], job_text: str, top_k: int = 20):
        self.fit_retriever(candidates)
        return self.retriever.search(job_text, top_k)

    @staticmethod
    def _lexical(left: str, right: str) -> float | None:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        matrix = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True).fit_transform([left, right])
        return float(cosine_similarity(matrix[0], matrix[1])[0, 0])

    def explain_result(self, result: ScreeningResult) -> dict[str, Any]:
        return {"score": result.score, "score_scale": "0_to_1_experimental", "components": result.components, "matched_evidence": result.matched, "missing_evidence": result.missing, "review_required": True, "automatic_rejection": False, "interpretation": "Research signal only; unavailable components remain null and require human review.", "provenance": result.provenance}

