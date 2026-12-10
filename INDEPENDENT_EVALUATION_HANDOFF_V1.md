# Independent Evaluation Handoff V1

## Purpose

This handoff defines the minimum evidence required before any Phase 14F research result can be considered for later engineering review. It does not authorize application integration or Phase 14G.

## Required data governance

1. Obtain written dataset license approval and document source URL, version, access date, permitted use and retention period.
2. Obtain consent or a documented lawful basis for resume-like documents; remove direct identifiers and unnecessary personal data.
3. Assign pseudonymous candidate and job group identifiers and keep the mapping outside model evaluation files.
4. Deduplicate exact and near-duplicate documents before splitting. Keep candidate/job/document groups disjoint across train, validation and frozen test sets.
5. Record source hashes, annotation version, split manifest and immutable dataset manifest.

## Annotation protocol

- Use two independent annotators before showing model outputs.
- Annotate evidence spans and uncertainty, not inferred personal attributes.
- Screen relevance, requirement status and ranking relevance must be separate fields.
- Integrity labels must distinguish contradiction, consistency, unknown and missing evidence.
- Never collect fraud, dishonesty or hiring-probability labels as if they were objective facts.
- Adjudicate disagreements with a blinded senior reviewer and retain the disagreement record.

Templates and procedures are under `evaluation/phase14f4/handoff/`.

## Acceptance evidence

Report macro-F1 and class-level errors for screening; NDCG@10 and Recall@K for grouped ranking; contradiction precision, recall, false-positive rate, abstention coverage and category-level errors for integrity. Report missing-evidence and ambiguous cases separately. Include subgroup and counterfactual analysis only where lawful, consented and statistically supportable.

The next reviewer must rerun the frozen scripts, verify checkpoint hashes, inspect evidence spans, compare validation-selected methods on an untouched test set, and confirm that every output retains human review, no automatic rejection and no fraud verdict safeguards.

