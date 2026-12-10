# Screening Dataset Schema V2

The canonical record format is JSON Lines. Nested objects are used so the same
record can support separate track views without collapsing evidence or nulls.

## Core record

| Field | Type | Required | Meaning |
|---|---|---:|---|
| `schema_version` | string | yes | `screening_dataset_v2` |
| `record_id` | string | yes | stable record ID |
| `candidate_group_id` | string | yes | opaque leakage-control group |
| `document_group_id` | string | yes | source/derived document group |
| `job_group_id` | string | yes | requisition/job group |
| `split` | enum | yes | `development`, `train`, `validation`, `test`, `external`, `illustrative` |
| `source_type` | enum | yes | `fictional`, `consented`, `licensed_public`, `derived` |
| `label_status` | enum | yes | `synthetic_development`, `human_single`, `human_adjudicated`, `frozen`, `unlabeled` |
| `human_label` | boolean | yes | whether a human label exists |
| `evaluation_eligible` | boolean | yes | independent evaluation eligibility |
| `provenance_ref` | string | yes | approved register key |
| `resume_text` | string/null | track-dependent | minimized text or controlled excerpt |
| `job_description` | string/null | track-dependent | minimized JD text or controlled excerpt |
| `review_required` | boolean | yes | ambiguity or human-review workflow flag |

## Skill and requirement objects

Skills use `skill_id`, `canonical_name`, `mention`, `start`, `end`, `status`,
`evidence_quality`, `negated`, `aspirational`, and `review_required`.
Requirements use `requirement_id`, `skill_id`, `priority`, `evidence_text`,
`start`, `end`, `classifier_label`, `human_label`, and `review_required`.
Priority is one of `mandatory`, `preferred`, `optional`, `not_required`, or
`unspecified`.

## Evidence objects

Experience, education, certification and project entries must preserve the
claim text/evidence reference, normalized fields only when justified, and an
evidence state of `supported`, `not_supported`, `ambiguous`, `contradictory`,
or `not_available`. Do not infer external verification or competence.

## Relevance and ranking objects

`relevance_grade` is an ordinal 0–4 or null. `ranking_position` is a positive
integer only for a complete reviewed job group; otherwise null. `ranking_state`
is `experimental_ranked`, `evidence_review`, `not_reranked`, or `withdrawn`.
Scores and probabilities are not labels and are not stored as hiring
probabilities in this dataset.

## Hard-negative object

`hard_negative` is null or contains `is_hard_negative`, `source_record_id`,
`construction_method`, `reason`, `overlap_type`, and `label_status`. Derived
records must remain linked to their source group and remain synthetic unless
independently annotated.
