from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass
class RetrievalHit:
    candidate_id: str
    score: float
    rank: int
    evidence: str


class TfidfRetriever:
    """Deterministic local lexical retriever used when semantic artifacts are unavailable."""

    version = "tfidf_retriever_v2"

    def __init__(self, max_features: int = 30000):
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, max_features=max_features)
        self._ids: list[str] = []
        self._matrix = None

    def fit(self, candidates: list[dict[str, Any]]) -> "TfidfRetriever":
        self._ids = [str(row.get("candidate_id") or row.get("candidate_group_id")) for row in candidates]
        self._matrix = self.vectorizer.fit_transform([str(row.get("text") or row.get("resume_text") or "") for row in candidates])
        return self

    def search(self, job_text: str, top_k: int = 20) -> list[RetrievalHit]:
        if self._matrix is None:
            raise RuntimeError("retriever is not fitted")
        scores = cosine_similarity(self.vectorizer.transform([job_text]), self._matrix)[0]
        order = np.argsort(-scores, kind="stable")[:top_k]
        return [RetrievalHit(self._ids[index], float(scores[index]), rank + 1, "local TF-IDF cosine similarity") for rank, index in enumerate(order)]


class OptionalLocalSBERT:
    """Local-only semantic adapter. It never downloads and reports a blocked state."""

    def __init__(self, model_path: str):
        self.model_path = model_path
        self.model = None
        self.reason: str | None = None

    def load(self) -> bool:
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(self.model_path, device="cpu", local_files_only=True)
            return True
        except Exception as exc:  # resource/artifact failures are part of the report
            self.reason = f"local-only semantic model unavailable: {type(exc).__name__}: {exc}"
            return False

    def similarity(self, left: str, right: str) -> float | None:
        if self.model is None and not self.load():
            return None
        vectors = self.model.encode([left, right], normalize_embeddings=True, show_progress_bar=False)
        return float(np.dot(vectors[0], vectors[1]))
