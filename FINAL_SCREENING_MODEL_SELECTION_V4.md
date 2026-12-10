# Final Screening Model Selection V4

## Decision status

Phase 14F-4 made validation-only research selections from existing Phase 14F-3 cached results and checkpoints. No model was retrained, copied into the application registry or promoted to production.

| Stage | Research selection | Validation evidence | Runtime role | Status |
|---|---|---:|---|---|
| Retrieval | TF-IDF cosine | NDCG@10 `0.8997`, Recall@5 `0.9240` | Primary lexical retrieval | Research only |
| Semantic fallback | Frozen/fine-tuned SBERT with FAISS | Existing comparison retained | Paraphrase/fallback retrieval | Research only |
| Fusion | Histogram Gradient Boosting | Macro-F1 `0.9787`, FPR `0.0340` | Structured relevance fusion | Research only |
| Ranking | Random Forest | NDCG@10 `0.9222`, Recall@5 `0.9248` | Grouped ranking diagnostic | Research only |

The ranking checkpoint is `evaluation/phase14f3/checkpoints/random_forest_v1.joblib`. The fusion checkpoint is `evaluation/phase14f3/checkpoints/histogram_gradient_boosting_v1.joblib`. Their hashes and feature contracts are recorded in `reports/core_ai_research_model_manifest_v1.json`.

## Feature integrity

The 17-feature contract is inference-time only. It contains lexical/semantic similarity, requirement coverage, relevance signals, negative/aspirational/familiarity indicators, evidence length and missing-evidence signals. Target labels, post-ranking outcomes and evaluation-only fields are not inputs. The feature contract and end-to-end review checks passed in the architecture verification.

## Ranking coverage and interpretation

The selected ranker ran on 1,089 synthetic test rows in `0.054069` seconds with an observed RSS delta of `121,950,208` bytes. The fictional end-to-end coverage retained ten research order outputs and ten evidence-review states; automatic rejection count was zero. Candidates outside Top-K remain visible.

Historical test results are included for transparency but were not used for selection: Random Forest NDCG@10 `0.8395` across 381 groups. All values are synthetic diagnostics, not calibrated hiring probabilities. Human review and abstention remain mandatory.

