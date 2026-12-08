# Candidate ranking (Phase 12G)

`POST /api/v1/jobs/{job_id}/rankings` is employer-only and uses only active applications for that employer's job. Only explicitly shared resumes enter the per-run FAISS index. The default retrieval/reranking limit is 50, bounded to 1–50.

The validation-selected neural pointwise estimator uses the exact 12-feature order from `models/ranking_v1/config.json`. Fine-tuned SBERT provides embeddings and FAISS retrieval. Candidates beyond the shortlist are `not_reranked`; unresolved evidence produces `evidence_review`; supported rows are `experimental_ranked`.

The calibrator targets synthetic relevance and is not a hiring-probability model. Names, contact details, and demographic characteristics are not structured ranking features, though raw resume text and semantic embeddings retain bias and privacy risks. Withdrawal invalidates future ranking eligibility and marks prior related results withdrawn/stale.
