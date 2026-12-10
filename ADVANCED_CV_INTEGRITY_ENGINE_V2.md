# Advanced CV Integrity Engine V2

## Phase 14E scope

This is a research-only, offline CPU engine for internal CV claim consistency. It is not a production API and does not classify a CV as fake or genuine.

`AdvancedCVIntegrityEngineV2` connects conservative claim extraction, normalization, bounded claim-pair generation, temporal rules, cross-section rules, a transparent lexical semantic adapter, a versioned technology-release reference, document-quality signals, the unchanged `anomaly_final_v1` autoencoder adapter, hybrid aggregation, evidence and abstention.

## Implemented

- Sentence claims retain exact character offsets, source text, section, normalized value and uncertainty.
- Claim pairs are filtered by shared entities/terms or compatible structured claim types.
- Temporal checks cover reversed intervals, duration discrepancies, overlapping roles, and technology release-year review signals.
- Cross-section checks cover negated/positive skill wording, qualification conflicts, ambiguous wording and missing credential detail.
- Document signals cover near-duplicate statements and repeated terms as weak review signals.
- Existing chronology and autoencoder artifacts are loaded only when the research engine is configured with the local artifact directory.
- Existing constrained NER was inspected and exercised through an offline local-only probe; its entities are evidence inputs, not relationship or fraud labels.
- Every result preserves evidence, alternatives, review-required state, abstention reasons and `fraud_verdict: null`.

## Verified and blocked

The fictional 12-case challenge executed end-to-end with valid offsets and the unchanged autoencoder. No local pretrained NLI checkpoint or acquired NLI transfer corpus was available, so the semantic component is explicitly a lexical research adapter and not represented as NLI performance. Human-labelled, leakage-safe CV integrity evaluation remains required.

See `reports/cv_integrity_end_to_end_verification_v1.json`, `reports/cv_integrity_semantic_experiments_v2.json`, and `reports/cv_integrity_hybrid_experiments_v2.json`.
