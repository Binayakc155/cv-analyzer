# Human Annotation Guide V2

## General rules

- Use only the authorized text visible in the task.
- Record evidence spans and uncertainty; do not infer facts from silence.
- Do not label a candidate as hireable, fraudulent or dishonest.
- Do not infer sensitive attributes or use contact details.
- Keep evaluator identity pseudonymous.
- Model predictions are hidden during initial annotation.

## Screening

Use the ordinal relevance labels `not_relevant`, `partially_relevant`, `relevant` and `insufficient_evidence`. Assess mandatory and preferred requirements separately. Record relevant experience, education, certification, project relevance, transferable skill evidence and evidence quality. Negative or aspirational language is not confirmed possession. A relevance label is not a hiring decision.

## Ranking

Annotate candidates within a job group using grades 0 through 3. Ties are allowed. Use `uncertain=true` when evidence is insufficient. Do not invent positions for candidates who cannot be compared. Keep evidence spans and disagreement notes.

## Integrity

Use `evidence_supported_contradiction`, `potential_inconsistency`, `no_contradiction_detected` or `insufficient_evidence`. Link both claims and their spans. Record category, subject compatibility, time-scope compatibility and neutral alternative explanations. Legitimate overlaps, freelance work, career changes and incomplete CVs are required difficult cases. No label establishes fraud or external truth.

## Agreement and adjudication

Two evaluators annotate independently. Raw agreement and Cohen's kappa are calculated for categorical labels; weighted kappa is used for ordinal relevance. Multi-evaluator agreement and unresolved cases are reported separately. A blinded adjudicator resolves only documented disagreements, preserving the original labels.

