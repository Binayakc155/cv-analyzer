# Phase 14H-1 — Experimental Core AI Integration

## Scope

Phase 14H-1 adds an isolated, backend-only research integration for the selected
Phase 14G screening and integrity components. It is additive and opt-in. Existing
matching, scoring, ranking, anomaly, authentication, authorization, database and
frontend paths remain unchanged.

The integration is not a production promotion. Every experimental response keeps
`review_required=true`, `production_qualified=false` and
`independent_evaluation_completed=false`.

## Opt-in controls

All flags default to `false`:

```text
EXPERIMENTAL_CORE_AI_ENABLED=false
EXPERIMENTAL_SCREENING_ENABLED=false
EXPERIMENTAL_INTEGRITY_ENABLED=false
EXPERIMENTAL_MANIFEST_PATH=evaluation/phase14g/manifests/frozen_model_manifest_v1.json
EXPERIMENTAL_MODEL_CACHE_ENTRIES=2
EXPERIMENTAL_MAX_CONCURRENCY=1
```

The experimental routes return not-found while disabled. Enabling them requires
all relevant flags and does not grant access to resume content: candidate previews
require candidate ownership, integrity previews require ownership or an active
employer application, and ranking previews require employer-owned jobs plus active
submitted applications.

## Screening integration

`app/services/experimental_core_ai_service.py` implements the Phase 14F3 feature
contract. TF-IDF cosine similarity is the primary local retrieval signal. Frozen
and optional fine-tuned local SBERT encoders provide semantic features when their
verified local artifacts load. The HGB fusion and RF ranker receive the exact 17
feature order from the frozen research contract.

Null values remain null in the returned explanation. The historical sklearn
checkpoint input boundary uses zero only for unavailable numeric inputs, and the
response states that policy explicitly; no zero is presented as evidence. Scores
are experimental model scores, never hiring probabilities. Results remain
`evidence_review`, and ranking positions never trigger rejection.

## Integrity integration

The Phase 14F4 research engine is loaded lazily from the frozen manifest. It uses
hybrid claim-pair retrieval, deterministic temporal/structured rules and the local
fine-tuned MiniLM NLI checkpoint. Existing anomaly outputs are not replaced or
mixed into the experimental semantic findings. The response keeps evidence spans,
abstention explanations, review requirements and `fraud_verdict=null`.

Semantic findings are possible inconsistencies requiring human review. They are not
fraud findings, intent determinations, probabilities or ranking penalties. Text-only
analysis cannot verify employment, education, certification or other external facts.

## Runtime safeguards

- The Phase 14G manifest is read-only and validated separately from
  `MODEL_REGISTRY.json`.
- Checkpoint paths are restricted to the project root and SHA-256 verified before
  loading.
- Hugging Face offline variables and `local_files_only=True` prevent downloads.
- Existing `LazyModelLoader`, bounded LRU caching and semaphore limits are reused.
- Model loading never occurs during FastAPI startup.
- Experimental outputs are not persisted and do not alter production scores,
  ranks, anomaly findings or database schemas.

## Verification

Run:

```powershell
.\.venv\Scripts\python.exe scripts\verify_experimental_core_ai.py
```

The command executes the existing services and experimental services in separate
fictional-data processes and writes:

- `reports/experimental_screening_integration_v1.json`
- `reports/experimental_integrity_integration_v1.json`
- `reports/experimental_core_ai_verification_v1.json`

The current verification loaded and inferred both experimental paths. Measured
screening inference was approximately 15.62 seconds with a 497.90 MB RSS delta;
integrity was approximately 2.87 seconds with a 449.47 MB RSS delta in the same
fictional process. These are local CPU smoke measurements, not performance
guarantees. Model-loading progress and an existing joblib Windows core-count
warning were observed. The historical scikit-learn serialization warning remains
documented by the existing baseline.

## Promotion blockers

No human-labelled independent benchmark is available. Existing model-selection
evidence is synthetic and evaluation-ineligible; integrity retrieval
generalization remains unresolved. Licensing/consent, fairness, calibration,
resource-boundary and production-readiness gates remain open. Phase 14H-2 frontend
integration is intentionally not started.
