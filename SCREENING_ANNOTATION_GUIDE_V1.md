# Screening Annotation Guide V1

## Annotation goal

Annotate what the resume and job description support, not whether a person is
hireable. Use only the approved source record and visible evidence. Do not infer
skills, seniority, qualification equivalence, or truth from absence of text.

## Requirement labels

- `mandatory`: explicitly required or clearly indispensable in the approved JD.
- `preferred`: desirable but not stated as essential.
- `unknown`: priority cannot be determined from the JD.

For each requirement, record canonical ID, exact evidence reference, and one of
`supported`, `not_supported`, `contradictory`, `ambiguous`, or `not_available`.
Negative or aspirational skill language must not be marked supported.

## Evidence tracks

Record experience, education, certification, and project evidence separately.
For experience, annotate claimed role, employer reference, duration precision,
recency, relevance evidence, and ambiguity. Do not calculate hidden duration or
assume a title is equivalent to a different title. Education and certification
claims are not externally verified by this annotation. Project evidence must be
linked to an explicit requirement only when the text supports that link.

## Relevance and ranking

Use a project-approved ordinal relevance grade from 0 to 4 only after the
annotator has reviewed the complete resume/JD pair. Keep the rubric and examples
with the approved dataset revision. Use null when the pair is not annotated.
Record ranking position only when annotators rank the complete candidate set for
the same job. Never assign positions to omitted, withdrawn, or unreviewed
candidates.

## Missing and ambiguous evidence

Annotate `unknown`, `ambiguous`, or `not_available` rather than guessing. A
missing resume statement does not establish that a candidate lacks the skill.
Add a review note when evidence is conflicting or when document parsing may have
lost context.

## Safety and quality controls

Annotators must not see model scores before independent labels. Do not use
historical hiring outcomes as ground truth without a separate bias review. Keep
candidate/document/job groups intact across splits. A second annotator and
adjudicator are required for mandatory qualification, ranking, contradiction,
and other high-impact disagreements.
