# Final Core AI Architecture V3

## Scope

This document records the Phase 14F-4 research architecture for CV screening and CV integrity analysis. It is an isolated research design under `evaluation/phase14f4/`; it is not an application deployment specification and does not promote any checkpoint to runtime.

## Screening path

1. Resume and job text are normalized into a typed contract.
2. TF-IDF cosine retrieval is the validation-selected primary lexical candidate generator.
3. Local SBERT/FAISS remains the semantic fallback for lexical misses and paraphrase-sensitive cases.
4. Structured inference-time features cover mandatory/preferred requirements, experience, education, certification, project relevance, role title, negation, aspiration, familiarity, keyword stuffing, evidence length and missing evidence.
5. Histogram Gradient Boosting is the validation-selected fusion diagnostic.
6. Random Forest is the validation-selected grouped ranking diagnostic.
7. Explanations retain evidence, null values, provenance and review state.

Selection evidence: TF-IDF validation NDCG@10 `0.8997`; HGB validation macro-F1 `0.9787`; Random Forest validation NDCG@10 `0.9222`. These are synthetic development measurements and are not hiring accuracy, hiring probabilities or production qualification.

## Integrity path

1. Complete resume text is processed into structured claim units with validated source offsets.
2. Hybrid claim-pair retrieval unions structured, lexical and local SBERT candidates.
3. The fine-tuned local MiniLM NLI checkpoint supplies semantic evidence for claim pairs.
4. Temporal, scope and structured reasoning adds neutral review observations.
5. Evidence validation separates strict evidence-supported contradictions from broader review signals.
6. Every observed anomaly remains `review_required`; `fraud_verdict` is null.

On the bounded 400-record validation subset, hybrid retrieval reached Recall@5 `0.8571`, meeting the research target. On the separate 400-record synthetic test subset, Recall@5 was `0.1000`; this failure is retained as a generalization blocker. On 16 complete fictional CVs, strict contradiction precision was `1.0000`, recall `0.3333`, and false-positive rate `0.0000`; broader review-signal precision was `0.2500` and recall `1.0000`.

## Boundaries and safeguards

- Screening relevance, ranking and integrity observations are separate outputs.
- No selected component is production-qualified or added to `MODEL_REGISTRY.json`.
- No model is loaded by the application from this research workspace.
- No output is an automatic rejection, hiring probability, fraud verdict or proof of dishonesty.
- Missing evidence and ambiguous claims remain distinguishable from contradiction.
- Independent human-labelled, consented and license-approved evaluation is required before any promotion decision.

