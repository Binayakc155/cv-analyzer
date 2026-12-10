# Core AI Research Limitations V1

This register prevents the Phase 14F-4 research evidence from being overstated.

## Evidence and data

- All Phase 14F-4 benchmarks are synthetic and marked `evaluation_eligible=false`.
- There are no independent human labels, consent records or complete upstream license approvals for promotion.
- Existing template-family and lexical shortcut risks remain; validation success does not imply unseen-language generalization.
- Human annotation, disagreement adjudication, anonymization, document grouping and frozen test-set procedures are prepared but not executed on real data.

## Integrity limitations

- Hybrid retrieval reaches the bounded validation target but has Recall@5 `0.1000` on the separately sampled synthetic test subset.
- Complete-CV strict contradiction recall is `0.3333`; broader review signals trade precision for recall.
- Reversed dates, scope, aspiration, negation, missing evidence and unusual careers require careful human review.
- Anomaly, contradiction and document signals are not proof of fraud or dishonesty.

## Screening limitations

- TF-IDF, HGB and Random Forest selections are validation-only research choices.
- Ranking and relevance scores are not hiring probabilities and do not justify automatic rejection.
- Experience, education, certification, project relevance and transferable skills remain dependent on evidence quality and missing-data handling.
- Calibration, subgroup fairness, real-world robustness and adverse-impact analysis require an independent approved benchmark.

## Operational limitations

- No Phase 14F-4 component is in the application runtime or `MODEL_REGISTRY.json`.
- The integrity engine is CPU-heavy: the 16-document run observed about 430 MB RSS increase.
- XGBoost, LightGBM and BM25 were not available in the current isolated environment; no unsupported comparison was fabricated.
- Research checkpoints and source artifacts remain immutable.

