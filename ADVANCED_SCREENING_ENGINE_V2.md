# Advanced CV Screening Engine V2

## Phase 14D scope

Phase 14D implements an isolated screening research engine under
`evaluation/phase14d/`. It is not imported by FastAPI, does not replace the
Phase 12G scorer/ranker, does not update `MODEL_REGISTRY.json`, and does not
modify the 71 transferred artifacts.

The pipeline is deliberately evidence-first:

1. Adapt a resume and job row into versioned structured representations.
2. Retrieve with a local TF-IDF index when a semantic encoder is unavailable.
3. Extract separate skill, experience, education, certification, project,
   occupational and evidence-quality features.
4. Fuse only available features with explicit available-weight renormalization.
5. Rank while retaining all candidates and `evidence_review` state.
6. Emit matched/missing evidence, provenance, null unavailable components and
   an abstention/review explanation.

The optional SBERT adapter is local-only (`local_files_only=True`) and returns
`null` when it cannot load. No external model download or API is used.

## Actual evidence

The current benchmark is the Phase 14C-4 public synthetic reference: 10,118
balanced pairs, split 5,000/2,374/2,744. It is marked `evaluation_eligible:
false` and `human_label:false`. Actual Phase 14D results are recorded in
`reports/advanced_screening_experiments_v2.json` and the robustness/ablation
reports. They are development measurements, not accuracy, hiring probabilities,
or evidence that the system is fit for employment decisions.

## Research gates remaining

- Recover or approve an independently human-labelled, consented and licensed
  screening benchmark.
- Rebuild hard negatives with construction reason, source record, group IDs and
  label-status metadata.
- Resolve template and near-duplicate shortcuts before locking evaluation.
- Run safe local SBERT/FAISS comparisons and a reranker only after those gates.
- Evaluate fairness, calibration, abstention and reviewer usefulness.

