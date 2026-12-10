# CV Integrity Dataset v1

## Purpose

This phase establishes a small fictional development pilot for CV consistency and integrity research. It is a software validation fixture, not evidence of fraud and not an evaluation benchmark.

## Dataset contents

Path: `evaluation/phase14c3/integrity/cv_integrity_pilot_v1.jsonl`

- 16 fictional cases.
- Relations: 5 `contradicts`, 3 `consistent`, 8 `unknown`.
- Categories cover employment duration, reversed dates, consistent overlap, conflicting experience, skill possession, education, certification, project and technology timelines, cross-section claims, duplicate content, misleading keyword overlap, ambiguous claims, insufficient evidence and unusual-but-consistent history.
- Every record has evidence text and validated character offsets.
- `human_label: false`, `evaluation_eligible: false`, `review_required: true` for all records.
- Manifest SHA-256: `53f6baa1b8d448c9c2f02de644fa02d9a2ccb69b1a4f5ecb3ab57d4ecac049d2`.

## Safety boundary

The labels are deterministic synthetic development labels. They must not be reported as human ground truth, used to claim model accuracy, or used to reject or penalize a candidate. An anomaly is a neutral review observation. Factual contradiction, insufficient evidence and an allegation requiring external verification are separate states.

## Preparation and validation

`generate_cv_integrity_pilot.py` creates the fixture. `validate_cv_integrity_dataset.py` checks schema, category coverage, relation values and exact evidence offsets. Focused tests assert the expected counts and provenance flags.

## Next data gate

Before an integrity model is trained or evaluated, acquire a licensed, anonymized, independently annotated corpus with document-level grouping, contradiction-category labels, abstention/ambiguous labels, adjudication records and a frozen test set. External checks such as employment or certification verification require separate lawful data sources and consent; they are not inferred from resume text.
