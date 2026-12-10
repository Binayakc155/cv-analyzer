# Independent Evaluation Protocol V1

## Status

This protocol is implemented and ready for approved data, but the human-label gate is not satisfied. Current eligible records: **0**. No independent metrics are reported.

## Tracks

The evaluation keeps three tracks separate:

- screening relevance and requirement evidence;
- grouped candidate ranking;
- CV claim consistency and integrity review.

Synthetic Phase 14F records are development evidence only and are excluded from all independent counts.

## Eligibility gate

A record may enter the frozen independent benchmark only when its source, revision, license, consent or lawful basis, PII review, anonymization method, retention policy, group keys, checksum and approval owner are recorded. Human labels must be created independently of model predictions. Candidate, document and job groups must not cross evaluation splits.

## Pilot targets

The minimum planning target is 20 consented anonymized CVs, 10 job descriptions, 100 relevance pairs, 100 contextual skill annotations, 50 integrity cases, 10 ranking groups and two independent evaluators. The expanded target is 50 CVs, 20 jobs, 200 relevance pairs, 200 skill annotations, 100 integrity cases, 20 ranking groups and three evaluators. These are targets, not fabricated records.

## Procedure

1. Approve a source and complete the provenance/consent record.
2. Remove direct identifiers and assign pseudonymous candidate, document and job groups.
3. Prepare tasks with the local annotation workbench; hide model outputs.
4. Obtain two independent annotations for each initial item.
5. Validate offsets, duplicates, near duplicates, group separation and completeness.
6. Adjudicate disagreements while preserving original annotations and unresolved ambiguity.
7. Freeze and hash the benchmark manifest.
8. Run the selected research pipelines once. Do not tune thresholds or models against the frozen evaluation set.

## Metrics

Screening uses macro-F1, per-class precision/recall, FPR, evidence accuracy and missing/uncertain error analysis. Ranking uses NDCG@5/10, Recall@5/10, MRR, coverage and abstention. Integrity uses extraction precision/recall, offset accuracy, claim-pair Recall@K, contradiction precision/recall, FPR, review-signal precision/recall, insufficient-evidence handling, document-level performance and abstention coverage. Latency and peak memory are reported separately.

Calibration and subgroup analysis are conditional on sufficient lawful, consented labels. No small pilot supports fairness certification or production qualification.

