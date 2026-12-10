# Screening Data Acquisition Report — Phase 14C-2B

Date: 2026-12-09

## Result

One small, non-PII occupational reference sample was acquired from the official O*NET 31.0 CSV endpoint. No resume/JD corpus, candidate profile, raw training dataset, private data, checkpoint or large archive was downloaded.

| Measure | Actual result |
|---|---:|
| Source rows downloaded | 1,016 |
| Raw file size | 268,030 bytes |
| Prepared sample rows | 20 |
| Human labels | 0 |
| Evaluation-eligible rows | 0 |
| Candidate PII | Not present in the acquired occupation table |
| Exact duplicates in prepared sample | 0 |
| Group leakage | Not applicable to this reference-only sample |
| Model training/comparison | Not run |

## Files and checksums

- Raw source: `evaluation/phase14c2/acquired/raw/onet_occupation_data_31_0.csv`
  - SHA-256: `a09eae1d6609686e44e05b7290993a1c8b523d8ca224bc0eedc194c855c3ee02`
- Prepared reference sample: `evaluation/phase14c2/acquired/prepared/onet_occupation_sample_v1.jsonl`
  - SHA-256: `993ac5a9eae1180d27623346391d3ebcc346cd3c2c617cb08a553028bd1fe4ca`
- Manifest: `evaluation/phase14c2/acquired/manifests/onet_occupation_sample_v1.json`

The raw file is the official O*NET 31.0 `occupation_data.csv` table. The prepared JSONL is a deterministic subset selected from technology, data, software, systems, network, security, information, project and analyst titles, capped at 20 records. It carries source provenance and is not a screening label set.

## Preparation and leakage checks

The acquisition script validates the expected three-column header, strips surrounding whitespace, rejects empty source rows, computes a SHA-256, and writes a bounded JSONL reference sample. The validator checks required provenance fields, rejects `evaluation_eligible: true`, requires `label_status: unlabeled_reference`, and checks exact normalized duplicates.

The existing screening preparation pipeline remains the validator for resume/JD tracks. The O*NET sample is intentionally kept in a separate occupational-reference format because it has no candidate, resume, job-group, relevance, ranking or evidence labels. It must not be merged into the independent evaluation workspace.

Actual validation commands:

- O*NET occupational validator: passed (`20` records, `0` errors, `0` exact duplicate records, `0` evaluation-eligible records).
- Existing screening pilot preparation: passed (`21` records, `4` hard negatives, `0` exact duplicates, `0` near-duplicate pairs, `0` group split conflicts).
- Focused Phase 14C-2 tests: `4 passed`.
- Python compilation of Phase 14C-2 scripts: passed.
- JSON validation for acquisition, readiness and manifest reports: passed.
- `git diff --check`: passed.

## Source decisions

- O*NET: approved for limited occupational normalization/reference use under CC BY 4.0.
- ESCO: not downloaded; official filtered-package workflow requires an interactive request and additional project-recorded acceptance/attribution.
- Djinni: not downloaded; the ACL paper reports MIT, but professional-profile privacy, provider terms, exact artifact checksum and redistribution/derivative conditions still require project approval.
- Resume/JD matching cards: not downloaded; inspected artifacts contain model-generated or non-human scores and unresolved upstream/license/privacy questions.

## Missing capabilities and blockers

The acquired sample cannot establish resume–JD relevance, contextual skill possession, mandatory/preferred labels, experience relevance, education/certification matching, project relevance, hard-negative validity or candidate ranking quality. Those tracks still require approved, provenance-complete, independently annotated data.

Historical project provenance remains unresolved because the Google Drive source is inaccessible and the recovered local material contains metadata/notebooks rather than verified raw datasets and human gold labels.

Next acquisition gate: obtain supervisor/data-use approval for one resume/JD source, then download only a documented small slice with a pinned checksum and privacy/retention record.
