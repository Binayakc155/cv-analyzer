from __future__ import annotations

import gc
import os
import re
import threading
import time
from pathlib import Path
from typing import Any, Iterable

import joblib
import numpy as np
import psutil
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import Settings, settings
from app.ml.cache import ModelCache
from app.ml.experimental_registry import ExperimentalModelRegistry
from app.ml.exceptions import ArtifactNotFoundError, ModelLoadError
from app.ml.loader import LazyModelLoader
from app.ml.registry import ModelRegistry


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


class ExperimentalFeatureDisabled(RuntimeError):
    pass


class ExperimentalInputError(ValueError):
    pass


def _normalize(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value).strip().lower())


def _words(value: Any) -> set[str]:
    return set(re.findall(r"[a-z][a-z0-9+#.-]{2,}", _normalize(value)))


def _values(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,) if value.strip() else ()
    if isinstance(value, Iterable):
        return tuple(str(item) for item in value if str(item).strip())
    return (str(value),)


def _coverage(have: set[str], required: Iterable[Any]) -> float | None:
    needed = {_normalize(value) for value in required if _normalize(value)}
    return None if not needed else len(have & needed) / len(needed)


def _education(candidate: Any, required: Any) -> float | None:
    if not candidate or not required:
        return None
    levels = {"high school": 0, "ba": 1, "bsc": 1, "bachelor": 1, "msc": 2, "mba": 2, "master": 2, "phd": 3}
    left, right = levels.get(_normalize(candidate)), levels.get(_normalize(required))
    return None if left is None or right is None else float(left >= right)


def _positive_score(model: Any, vector: np.ndarray) -> float:
    probabilities = model.predict_proba(vector)
    classes = list(getattr(model, "classes_", [0, 1]))
    try:
        index = classes.index(1)
    except ValueError:
        index = min(1, probabilities.shape[1] - 1)
    return float(probabilities[0][index])


class ExperimentalCoreAIService:
    """Opt-in Phase 14H-1 integration, isolated from production model services."""

    def __init__(self, project_root: Path | None = None, settings_obj: Settings | None = None) -> None:
        self.project_root = (project_root or Path(__file__).resolve().parents[2]).resolve()
        self.settings = settings_obj or settings
        self.registry = ExperimentalModelRegistry(self.project_root, self.settings.experimental_manifest_path)
        self.local_registry = ModelRegistry(self.project_root)
        self.loader = LazyModelLoader(ModelCache(max_entries=max(2, self.settings.experimental_model_cache_entries)))
        self._screening_slot = threading.BoundedSemaphore(max(1, self.settings.experimental_max_concurrency))
        self._integrity_slot = threading.BoundedSemaphore(1)

    def _require(self, kind: str) -> None:
        if not self.settings.experimental_core_ai_enabled:
            raise ExperimentalFeatureDisabled("Experimental core AI integration is disabled")
        if kind == "screening" and not self.settings.experimental_screening_enabled:
            raise ExperimentalFeatureDisabled("Experimental screening integration is disabled")
        if kind == "integrity" and not self.settings.experimental_integrity_enabled:
            raise ExperimentalFeatureDisabled("Experimental integrity integration is disabled")

    def _validate_text(self, value: str, name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ExperimentalInputError(f"{name} must contain non-empty text")
        if len(value) > self.settings.max_extracted_text_chars:
            raise ExperimentalInputError(f"{name} exceeds the configured text limit")
        return value

    def _load_joblib(self, identifier: str) -> Any:
        path = self.registry.resolve(identifier, verify=True)
        if path is None:
            raise ArtifactNotFoundError(f"No checkpoint is configured for {identifier}")
        return joblib.load(path)

    def _load_sbert(self, identifier: str) -> Any:
        path = self.registry.resolve(identifier, verify=True)
        if path is None:
            raise ArtifactNotFoundError(f"No checkpoint is configured for {identifier}")
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(str(path), device="cpu", local_files_only=True)
        model.max_seq_length = 256
        return model

    def _load_optional_finetuned_sbert(self) -> Any:
        # This artifact is part of the verified Phase 12A transfer, but is not
        # one of the five Phase 14G frozen model-manifest entries. It is optional
        # and never substitutes for the frozen encoder.
        marker = "models/matching_sbert_v1/finetuned_encoder/model.safetensors"
        path = self.local_registry.resolve(marker, verify=True)
        model_dir = path.parent
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(str(model_dir), device="cpu", local_files_only=True)
        model.max_seq_length = 256
        return model

    def _screening_features(
        self,
        resume_text: str,
        job_text: str,
        resume_fields: dict[str, Any],
        job_fields: dict[str, Any],
        frozen_similarity: float | None,
        finetuned_similarity: float | None,
    ) -> dict[str, float | None]:
        resume_tokens, job_tokens = _words(resume_text), _words(job_text)
        resume_skills = {_normalize(value) for value in _values(resume_fields.get("skills"))}
        mandatory = _values(job_fields.get("mandatory_skills"))
        preferred = _values(job_fields.get("preferred_skills"))
        have_certifications = {_normalize(value) for value in _values(resume_fields.get("certifications"))}
        required_certifications = _values(job_fields.get("required_certifications"))
        have_projects = {_normalize(value) for value in _values(resume_fields.get("projects"))}
        required_projects = _values(job_fields.get("projects_required"))
        role_tokens = _words(resume_fields.get("role"))
        title_tokens = _words(job_fields.get("job_title"))
        lower = _normalize(resume_text)
        years = resume_fields.get("years_experience")
        required_years = job_fields.get("required_years")
        try:
            experience = None if years is None or required_years is None else min(float(years) / max(float(required_years), 1.0), 1.0)
        except (TypeError, ValueError):
            experience = None
        values: dict[str, float | None] = {
            "lexical_similarity": None,
            "frozen_sbert_similarity": frozen_similarity,
            "finetuned_sbert_similarity": finetuned_similarity,
            "mandatory_skill_coverage": _coverage(resume_skills, mandatory),
            "preferred_skill_coverage": _coverage(resume_skills, preferred),
            "experience_relevance": experience,
            "education_relevance": _education(resume_fields.get("education"), job_fields.get("required_education")),
            "certification_relevance": _coverage(have_certifications, required_certifications),
            "project_relevance": _coverage(have_projects, required_projects),
            "role_title_relevance": None if not role_tokens or not title_tokens else len(role_tokens & title_tokens) / len(role_tokens | title_tokens),
            "missing_mandatory_rate": None if not mandatory else len({_normalize(value) for value in mandatory} - resume_skills) / len({_normalize(value) for value in mandatory}),
            "negation_indicator": float(bool(re.search(r"\b(no|not|never|without|did not|does not|didn't|doesn't)\b", lower))),
            "aspiration_indicator": float(bool(re.search(r"\b(learning|aspirational|hope to|want to|studying|currently learning)\b", lower))),
            "familiarity_indicator": float(bool(re.search(r"\b(familiar with|exposure to|read about|workshop)\b", lower))),
            "keyword_stuffing_indicator": float(bool(resume_tokens) and len(job_tokens & resume_tokens) / len(resume_tokens) > 0.35),
            "evidence_length_signal": min(len(resume_text) / 1200.0, 1.0),
        }
        values["missing_evidence_rate"] = sum(values.get(name) is None for name in ("mandatory_skill_coverage", "preferred_skill_coverage", "experience_relevance", "education_relevance", "certification_relevance", "project_relevance", "role_title_relevance")) / 7.0
        return values

    def screen_resume_job(
        self,
        resume_text: str,
        job_text: str,
        *,
        resume_fields: dict[str, Any] | None = None,
        job_fields: dict[str, Any] | None = None,
        candidate_id: str | None = None,
        job_id: str | None = None,
        _semantic_overrides: dict[str, float | None] | None = None,
        _faiss_retrieval_rank: int | None = None,
    ) -> dict[str, Any]:
        self._require("screening")
        resume_text = self._validate_text(resume_text, "resume_text")
        job_text = self._validate_text(job_text, "job_text")
        started = time.perf_counter()
        process = psutil.Process()
        rss_before = process.memory_info().rss / (1024 * 1024)
        warnings: list[str] = []
        failures: list[dict[str, str]] = []
        frozen_similarity: float | None = None
        finetuned_similarity: float | None = None
        with self._screening_slot:
            lexical = float(cosine_similarity(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True).fit_transform([resume_text, job_text]))[0, 1])
            if _semantic_overrides is not None and "frozen_sbert_similarity" in _semantic_overrides:
                frozen_similarity = _semantic_overrides["frozen_sbert_similarity"]
            else:
                try:
                    frozen = self.loader.get("experimental:matching_sbert_v1_frozen", lambda: self._load_sbert("matching_sbert_v1_frozen"))
                    vectors = frozen.encode([resume_text, job_text], normalize_embeddings=True, show_progress_bar=False)
                    frozen_similarity = float(np.dot(vectors[0], vectors[1]))
                except Exception as exc:
                    failures.append({"component": "frozen_sbert", "error": f"{type(exc).__name__}: {exc}"})
                    warnings.append("Frozen SBERT semantic fallback is unavailable; lexical evidence remains available.")
            if _semantic_overrides is not None and "finetuned_sbert_similarity" in _semantic_overrides:
                finetuned_similarity = _semantic_overrides["finetuned_sbert_similarity"]
            else:
                try:
                    finetuned = self.loader.get("experimental:matching_sbert_v1_finetuned", self._load_optional_finetuned_sbert)
                    vectors = finetuned.encode([resume_text, job_text], normalize_embeddings=True, show_progress_bar=False)
                    finetuned_similarity = float(np.dot(vectors[0], vectors[1]))
                except Exception as exc:
                    failures.append({"component": "finetuned_sbert", "error": f"{type(exc).__name__}: {exc}"})
                    warnings.append("Fine-tuned SBERT feature is unavailable; it was not replaced with a fabricated value.")
            raw_features = self._screening_features(resume_text, job_text, resume_fields or {}, job_fields or {}, frozen_similarity, finetuned_similarity)
            raw_features["lexical_similarity"] = lexical
            model_vector = np.asarray([[float(raw_features[name]) if raw_features[name] is not None else 0.0 for name in FEATURE_NAMES]], dtype=np.float32)
            fusion_score: float | None = None
            ranking_score: float | None = None
            try:
                fusion = self.loader.get("experimental:screening_hgb", lambda: self._load_joblib("screening_fusion_hgb_phase14f3"))
                fusion_score = _positive_score(fusion, model_vector)
            except Exception as exc:
                failures.append({"component": "hgb_fusion", "error": f"{type(exc).__name__}: {exc}"})
                warnings.append("Experimental HGB fusion is unavailable; no replacement score was generated.")
            try:
                ranker = self.loader.get("experimental:screening_random_forest", lambda: self._load_joblib("screening_ranking_random_forest_phase14f3"))
                ranking_score = _positive_score(ranker, model_vector)
            except Exception as exc:
                failures.append({"component": "random_forest_ranker", "error": f"{type(exc).__name__}: {exc}"})
                warnings.append("Experimental ranking checkpoint is unavailable; no replacement ranking score was generated.")
        rss_after = process.memory_info().rss / (1024 * 1024)
        return {
            "status": "evidence_review",
            "candidate_id": candidate_id,
            "job_id": job_id,
            "experimental_score": fusion_score,
            "ranking_score": ranking_score,
            "score_scale": "0_to_1_experimental_model_score_not_probability",
            "features": raw_features,
            "feature_names": list(FEATURE_NAMES),
            "available_features": [name for name, value in raw_features.items() if value is not None],
            "missing_features": [name for name, value in raw_features.items() if value is None],
            "model_input_policy": "Unavailable feature values remain null in the explanation; the research sklearn checkpoint receives zero only at its internal input boundary, matching the Phase 14F3 feature pipeline.",
            "retrieval": {"primary": "tfidf_cosine", "primary_score": lexical, "semantic_fallback_available": frozen_similarity is not None, "faiss_used": _faiss_retrieval_rank is not None, "faiss_retrieval_rank": _faiss_retrieval_rank},
            "review_required": True,
            "automatic_rejection": False,
            "production_qualified": False,
            "independent_evaluation_completed": False,
            "model_provenance": {
                "manifest": self.registry.version,
                "fusion": "screening_fusion_hgb_phase14f3",
                "ranker": "screening_ranking_random_forest_phase14f3",
                "frozen_encoder": "matching_sbert_v1_frozen",
                "finetuned_encoder": "matching_sbert_v1_finetuned_optional",
                "device": "cpu",
                "research_dataset": "synthetic_phase14f3_or_phase14f2",
            },
            "timing": {"total_seconds": round(time.perf_counter() - started, 6), "rss_before_mb": round(rss_before, 2), "rss_after_mb": round(rss_after, 2), "rss_delta_mb": round(rss_after - rss_before, 2)},
            "warnings": warnings + ["Experimental screening output is a review signal, not a hiring probability or automatic decision."],
            "fallbacks": failures,
        }

    def rank_candidates(self, job_text: str, candidates: list[dict[str, Any]], *, job_fields: dict[str, Any] | None = None, top_k: int = 50) -> dict[str, Any]:
        self._require("screening")
        if not candidates:
            raise ExperimentalInputError("candidates must not be empty")
        if not 1 <= top_k <= 50:
            raise ExperimentalInputError("top_k must be between 1 and 50")
        semantic_overrides: dict[str, dict[str, float | None]] = {}
        retrieval_ranks: dict[str, int] = {}
        batch_failures: list[dict[str, str]] = []
        try:
            frozen = self.loader.get("experimental:matching_sbert_v1_frozen", lambda: self._load_sbert("matching_sbert_v1_frozen"))
            texts = [str(candidate.get("text") or "") for candidate in candidates]
            vectors = np.asarray(frozen.encode(texts + [job_text], normalize_embeddings=True, batch_size=8, show_progress_bar=False), dtype="float32")
            import faiss

            index = faiss.IndexFlatIP(vectors.shape[1])
            index.add(vectors[:-1])
            similarities, order = index.search(vectors[-1:], len(candidates))
            for position, (similarity, index_value) in enumerate(zip(similarities[0], order[0]), start=1):
                candidate_id = str(candidates[int(index_value)].get("candidate_id"))
                semantic_overrides.setdefault(candidate_id, {})["frozen_sbert_similarity"] = float(similarity)
                retrieval_ranks[candidate_id] = position
        except Exception as exc:
            batch_failures.append({"component": "faiss_frozen_sbert_retrieval", "error": f"{type(exc).__name__}: {exc}"})
        try:
            finetuned = self.loader.get("experimental:matching_sbert_v1_finetuned", self._load_optional_finetuned_sbert)
            texts = [str(candidate.get("text") or "") for candidate in candidates]
            vectors = np.asarray(finetuned.encode(texts + [job_text], normalize_embeddings=True, batch_size=8, show_progress_bar=False), dtype="float32")
            for candidate, similarity in zip(candidates, np.dot(vectors[:-1], vectors[-1])):
                semantic_overrides.setdefault(str(candidate.get("candidate_id")), {})["finetuned_sbert_similarity"] = float(similarity)
        except Exception as exc:
            batch_failures.append({"component": "finetuned_sbert_batch", "error": f"{type(exc).__name__}: {exc}"})
        rows = []
        seen: set[str] = set()
        for candidate in candidates:
            candidate_id = str(candidate.get("candidate_id") or "")
            if not candidate_id or candidate_id in seen:
                raise ExperimentalInputError("candidate IDs must be present and unique")
            seen.add(candidate_id)
            output = self.screen_resume_job(str(candidate.get("text") or ""), job_text, resume_fields=dict(candidate.get("resume_fields") or {}), job_fields=job_fields or {}, candidate_id=candidate_id, job_id=str((job_fields or {}).get("job_id") or "") or None, _semantic_overrides=semantic_overrides.get(candidate_id), _faiss_retrieval_rank=retrieval_ranks.get(candidate_id))
            output["retrieval_rank"] = retrieval_ranks.get(candidate_id)
            if batch_failures:
                output["fallbacks"].extend(batch_failures)
            rows.append(output)
        ranked = sorted(rows, key=lambda row: (row.get("ranking_score") is not None, row.get("ranking_score") if row.get("ranking_score") is not None else -1.0, str(row.get("candidate_id"))), reverse=True)
        for position, row in enumerate(ranked[:top_k], start=1):
            if row.get("ranking_score") is not None:
                row["experimental_rank"] = position
                row["status"] = "evidence_review"
            else:
                row["experimental_rank"] = None
                row["status"] = "not_reranked"
        for row in ranked[top_k:]:
            row["experimental_rank"] = None
            row["status"] = "not_reranked"
        return {"job_id": (job_fields or {}).get("job_id"), "candidates": ranked, "top_k": top_k, "retrieval": {"primary": "tfidf_cosine", "semantic_fallback": "local_frozen_sbert_faiss", "faiss_used": bool(retrieval_ranks), "fallbacks": batch_failures}, "review_required": True, "automatic_rejection": False, "production_qualified": False, "independent_evaluation_completed": False, "limitations": ["Ranking is a research diagnostic over authorized application records; it is not a hiring decision or probability."], "model_provenance": {"manifest": self.registry.version, "ranker": "screening_ranking_random_forest_phase14f3", "device": "cpu"}}

    def _load_integrity(self) -> Any:
        nli = self.registry.resolve("integrity_nli_phase14f2_minilm_finetuned", verify=True)
        sbert = self.registry.resolve("matching_sbert_v1_frozen", verify=True)
        if nli is None or sbert is None:
            raise ArtifactNotFoundError("Integrity checkpoints are not available")
        from evaluation.phase14f4.src.final_integrity_engine import FinalIntegrityResearchEngine

        return FinalIntegrityResearchEngine(nli, sbert, self.project_root / "evaluation/phase14e/knowledge/technology_release_dates_v1.json")

    def analyze_integrity(self, resume_text: str, *, document_id: str = "authorized-resume") -> dict[str, Any]:
        self._require("integrity")
        resume_text = self._validate_text(resume_text, "resume_text")
        started = time.perf_counter()
        process = psutil.Process()
        rss_before = process.memory_info().rss / (1024 * 1024)
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        with self._integrity_slot:
            engine = self.loader.get("experimental:integrity_final_engine", self._load_integrity)
            result = engine.analyze_resume(resume_text, document_id=document_id)
        rss_after = process.memory_info().rss / (1024 * 1024)
        result["fraud_verdict"] = None
        result["review_required"] = True
        result["production_qualified"] = False
        result["independent_evaluation_completed"] = False
        result["model_provenance"] = {**result.get("model_provenance", {}), "application_integration": True, "production_qualified": False, "independent_evaluation_completed": False, "fine_tuned_nli_is_review_assistant_only": True, "device": "cpu"}
        result["timing"] = {"total_seconds": round(time.perf_counter() - started, 6), "rss_before_mb": round(rss_before, 2), "rss_after_mb": round(rss_after, 2), "rss_delta_mb": round(rss_after - rss_before, 2)}
        result["warnings"] = ["Semantic findings are potential inconsistencies requiring human review; they are not fraud findings or probabilities.", "The integrity retrieval and NLI components were developed and selected on synthetic, evaluation-ineligible data.", "External verification of education, employment, certification or intent is outside this text-only service."]
        result["screening_separation"] = {"screening_score_changed": False, "ranking_score_changed": False, "automatic_rejection": False}
        return result

    def clear_cache(self) -> None:
        self.loader.cache.clear()
        gc.collect()
