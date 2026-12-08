# Job recommendation

Phase 12I exposes:

- `POST /api/v1/resumes/{resume_id}/recommendations/generate`
- `GET /api/v1/resumes/{resume_id}/recommendations`
- `GET /api/v1/recommendations/{recommendation_id}`

Only candidates can generate or retrieve recommendations for their own extracted resumes. The catalog contains only published PostgreSQL jobs. Location, employment type, title, bounded top-k, pagination, duplicate-description presentation, and empty-catalog handling are supported. Draft and closed jobs are excluded; closed jobs cannot be retrieved from historical recommendation endpoints.

The implementation reuses the selected local `RecommendationEngine`, frozen SBERT encoder, FAISS `IndexFlatIP`, and skill engine. The exact fusion is:

`score = 0.25 * weighted_skill + 0.75 * clip((semantic_cosine + 1) / 2, 0, 1)`

The warning threshold is `0.8713104724884033`, selected from synthetic validation. It is only a warning and never hides or excludes jobs. Recommendation scores are relevance signals, not hiring probabilities. Matched skills, missing or unconfirmed requirements, evidence-review flags, model versions, job versions, catalog version, and explanations are persisted.

Recommendation rows retain resume/job versions and stale state. Resume extraction changes and job content/publication changes mark prior rows stale. Resume inconsistency flags are not used as recommendation penalties. No external jobs are scraped or invented, and personalized learning roadmaps remain deferred to Phase 12J.

All inference is local, CPU-only, lazy-loaded, and offline. The current prototype uses fictional test data; production deployment needs background workers, stronger isolation, monitoring, and evaluation on representative real catalogs.
