# Advanced Screening Optimization V3

## Scope and guardrails

Phase 14F-3 is an isolated research workspace. It does not change FastAPI,
Next.js, PostgreSQL, the application model registry or any original checkpoint.
Every result in this phase is synthetic development evidence and
`evaluation_eligible=false`. Scores are relevance diagnostics requiring human
review, never hiring probabilities or automatic rejection rules.

## Data and leakage controls

The clean source contains 4,615 records: 2,536 train, 990 validation and 1,089
test. Candidate and job group cross-split leakage and exact duplicate checks are
zero. The source is still one `public_matching_v1` template family and is not an
independent benchmark. Phase 14F-3 adds 640 train-only hard-negative
augmentations and a 56-record, four-template-family final challenge. The
challenge has 36 negative and 20 positive synthetic reference labels, but those
labels are not human ground truth.

The feature matrix has 17 inference-available features. Labels, construction
reasons and split metadata are not used as features. Missing evidence is kept as
an explicit rate; unavailable fields are not treated as positive evidence.

## Executed optimization evidence

- TF-IDF cosine: full clean test macro-F1 0.9194, NDCG@10 0.8206,
  Recall@5 0.8392.
- Frozen SBERT: macro-F1 0.6023, NDCG@10 0.7553, Recall@5 0.8377.
- Fine-tuned SBERT: macro-F1 0.6549, NDCG@10 0.7704, Recall@5 0.8371.
- Histogram-gradient hybrid: macro-F1 0.9751, NDCG@10 approximately 0.8387,
  Recall@5 0.8399 on the same synthetic test copy.
- RankNet: NDCG@10 0.8256 and Recall@5 0.8390 in the bounded experiment.

The stronger hybrid classification values and the challenge failure pattern are
consistent with shortcut/template effects. On the four-style challenge,
histogram gradient boosting produced no positive predictions at its validation
threshold, while pointwise logistic marked most negative categories positive.
This is a failure diagnostic, not a tuning target or a production selection.

Retrieval compared TF-IDF, frozen SBERT, fine-tuned SBERT and a simple SBERT
mean. FAISS `IndexFlatIP` was available locally. BM25 was not installed, so no
BM25 result is claimed. The existing neural ranker remains an abstention
reference when evidence is unresolved.

## Research decision

No model is promoted. The next credible gate is an approved, anonymized,
human-labelled benchmark with independent document/template families,
fine-grained hard-negative reasons, group-safe splits and a locked test set.
Only after that gate should larger SBERT/cross-encoder/ranking training or
application integration be considered.

Evidence: `reports/screening_semantic_evaluation_v3.json`,
`reports/screening_retrieval_optimization_v2.json`,
`reports/screening_hybrid_optimization_v4.json`,
`reports/screening_learning_to_rank_v2.json`,
`reports/screening_hard_negative_evaluation_v2.json`,
`reports/screening_ablation_v2.json` and the Phase 14F-3 data manifest.
