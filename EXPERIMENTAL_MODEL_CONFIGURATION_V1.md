# Experimental Model Configuration V1

## Frozen manifest

The runtime reads:

`evaluation/phase14g/manifests/frozen_model_manifest_v1.json`

This is a separate read-only inventory. It is not copied into or merged with
`MODEL_REGISTRY.json`. The application registry remains the source of truth for
the existing production-candidate prototype artifacts.

| Identifier | Role | Runtime status |
| --- | --- | --- |
| `screening_retrieval_tfidf_v1` | Primary lexical retrieval | Available without a checkpoint |
| `matching_sbert_v1_frozen` | Screening semantic feature and integrity retrieval | SHA-256 verified before load |
| `screening_fusion_hgb_phase14f3` | 17-feature experimental fusion score | SHA-256 verified before load |
| `screening_ranking_random_forest_phase14f3` | 17-feature experimental rank signal | SHA-256 verified before load |
| `integrity_nli_phase14f2_minilm_finetuned` | Claim-pair review assistant | SHA-256 verified before load |

The existing transferred `models/matching_sbert_v1/finetuned_encoder` is an
optional screening feature because it is present in the Phase 12A transfer
inventory but is not a separate Phase 14G frozen-manifest row. Its local model
file is verified through the existing artifact registry. If it cannot load, the
feature remains null and the result records a fallback warning.

## Feature contract

The screening checkpoints receive this exact order:

```text
lexical_similarity
frozen_sbert_similarity
finetuned_sbert_similarity
mandatory_skill_coverage
preferred_skill_coverage
experience_relevance
education_relevance
certification_relevance
project_relevance
role_title_relevance
missing_mandatory_rate
negation_indicator
aspiration_indicator
familiarity_indicator
keyword_stuffing_indicator
evidence_length_signal
missing_evidence_rate
```

The runtime feature explanation reports available and missing features separately.
No target-derived or synthetic label field is consumed at inference time.

## Integrity contract

The local NLI checkpoint emits `entailment`, `contradiction` and `neutral` scores
for retrieved claim pairs. The application maps contradiction output only to a
potential inconsistency review signal. Deterministic date and structured findings
remain separate, and no `fraud_verdict` is generated.

## Cache and concurrency

The default cache holds two initialized objects and extraction/integrity execution
is bounded to one concurrent operation. These values are intended for local CPU
development. A deployment worker or queue is required for production-scale
throughput, which is outside this phase.

## Failure behavior

Missing or hash-mismatched checkpoints produce a component-specific failure. The
screening response can retain TF-IDF and other verified components while leaving
unavailable semantic/model values null. Integrity model initialization failure is
reported as experimental integration unavailable. No external download, fallback
API, retraining, fabricated score or original-checkpoint modification is allowed.
