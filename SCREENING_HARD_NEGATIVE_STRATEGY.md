# Screening Hard-Negative Strategy

## Purpose

Hard negatives test whether a screen distinguishes evidence and context from
keyword overlap. They are development/training candidates only until reviewed;
they are never treated as human ground truth by construction.

## Required hard-negative families

- Negated skill: “no production experience with Python.”
- Aspirational skill: “planning to learn Kubernetes.”
- Familiarity-only skill against an experienced requirement.
- Transferable skill with related but non-equivalent technology.
- Keyword overlap in a project title without supporting work evidence.
- Correct mandatory skills but missing education/certification evidence.
- Strong semantic similarity with an unresolved or ambiguous requirement.
- Overlapping employment that is legitimate consulting, part-time work or study.
- Template/duplicate text with different candidate or job groups.

## Construction controls

Each derived record must retain `source_record_id`, `construction_method`,
`hard_negative_reason`, `label_status`, and the original group IDs. Do not
rewrite a test record to create a negative. Generate derived records only from
the training partition after the split is frozen. Do not use model predictions
to assign the target label.

The preparation script accepts explicit human- or researcher-authored text
variants. It does not call an external model or invent a relevance label. The
pilot marks every constructed example synthetic and evaluation-ineligible.

## Evaluation

Report false-positive rate and review coverage by hard-negative family, along
with Recall@K/NDCG changes for candidate groups. Preserve nulls and abstentions.
An error on a hard negative is a robustness observation, not proof that a
candidate lacks a skill or is deceptive.
