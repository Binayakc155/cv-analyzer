# Core Benchmark Design V1

## Scope

This benchmark separates CV screening from CV consistency review. It is an
evaluation design, not a training authorization. The isolated implementation
is under `evaluation/phase14c1/` and is not imported by the application.

## Screening track

Each record is grouped by candidate, document, and job. The annotation unit
contains requirement priority, evidence status, relevant experience, education,
certification, project evidence, an ordinal relevance grade, and a job-level
ranking position when a frozen human ranking exists.

Required views:

- entity/requirement evidence precision, recall and macro F1;
- mandatory/preferred requirement coverage with unknown and missing evidence;
- experience, education, certification and project evidence error analysis;
- retrieval Recall@K;
- ranking NDCG@10, Recall@K, MRR and pairwise accuracy;
- calibration and abstention coverage where scores are emitted;
- subgroup and counterfactual sensitivity only where lawful labels and review
  controls exist.

No relevance grade is inferred from an application, click, interview, or hire
outcome without human review. Ranking positions remain null when unavailable.

## Consistency track

The annotation unit is a pair of claims or a structured claim and a text claim.
Each claim stores section/evidence references, offsets or reviewed excerpts,
subject, predicate, normalized value, temporal precision, and source record.

Labels are `entails`, `contradicts`, `consistent`, `unknown`, and
`not_comparable`. Reason codes include date, duration, reversed-date, role,
credential, skill-scope, technology-timeline, duplicate/stuffing, document
integrity, no-conflict, and insufficient-evidence cases.

`unknown`, `not_comparable`, and insufficient evidence are first-class results.
They must never be converted to contradiction, fraud, dishonesty, or a ranking
penalty.

## Split and leakage controls

- Group candidate, document, job, employer/platform, and near-duplicate IDs.
- Keep all renderings, paraphrases and derived claims with their source group.
- Use source/time splits where timestamps are available.
- Freeze the test manifest before model selection and record its hash.
- Run exact, normalized, MinHash or embedding duplicate checks before split.
- Do not create hard negatives or paraphrases from the locked test set.

## Annotation operations

Use at least two independent annotators for high-impact labels. Preserve each
annotation, rationale, uncertainty and disagreement. Adjudicate only after
independent work, and retain the adjudicated decision plus the disagreement
record. Report agreement by label/category; do not hide ambiguous cases.

## Readiness gates

No benchmark is ready for model comparison until source/license/consent records,
anonymization review, split manifest, duplicate report, annotation protocol,
adjudication plan, frozen test hash, and data dictionary are complete.
