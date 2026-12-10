# Core AI Independent Evaluation V1

## Acceptance state

Both engines remain **research prototypes** and **require further development**.

### Screening

The selected TF-IDF/SBERT fallback, HGB fusion and Random Forest ranking stack is suitable for controlled academic demonstration on synthetic evidence only. Independent evaluation is pending. The validation-selected metrics cannot be used as real-world screening accuracy or hiring probabilities.

### Integrity

The selected hybrid claim retrieval plus MiniLM/rules engine is suitable for controlled academic demonstration of evidence-linked review signals only. The synthetic test retrieval Recall@5 of `0.1000` is a major generalization blocker. Contradiction observations are not fraud findings.

## Current reports

The Phase 14G reports intentionally contain null independent metrics:

- `reports/screening_independent_evaluation_v1.json`
- `reports/integrity_independent_evaluation_v1.json`
- `reports/inter_annotator_agreement_v1.json`

This is an honest pending state, not a failed model result and not permission to substitute synthetic labels.

## Promotion rule

No checkpoint may be promoted to application runtime until an approved, frozen, independently annotated benchmark has passed provenance, leakage, agreement, error-analysis, calibration and safety review. `MODEL_REGISTRY.json` remains unchanged.

