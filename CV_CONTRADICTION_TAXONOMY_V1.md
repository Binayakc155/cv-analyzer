# CV Contradiction Taxonomy v1

The taxonomy separates evidence-backed textual inconsistency from missing evidence and claims that need external verification.

| Category | Definition | Typical evidence | Safe system action |
|---|---|---|---|
| `employment_duration_contradiction` | Stated duration conflicts with supplied dates | date arithmetic and claimed tenure | flag for review |
| `reversed_dates` | A period's end precedes its start | explicit dates | flag, do not infer intent |
| `overlapping_employment_consistent` | Overlap is present but explained or plausible | concurrent roles, part-time or contract wording | retain as consistent/uncertain |
| `conflicting_experience_claims` | Two resume claims disagree | role, employer or duration statements | flag with evidence spans |
| `skill_possession_contradiction` | Possession wording conflicts with negation or explicit lack | “no experience” versus “expert” | require review |
| `education_inconsistency` | Education claims conflict internally | degree, institution or dates | flag, do not call fabricated |
| `certification_inconsistency` | Certification details conflict or are incomplete | issuer, credential, date | require verification |
| `project_timeline_contradiction` | Project dates or status conflict | project chronology | flag with uncertainty |
| `technology_timeline_contradiction` | Technology claim conflicts with a stated historical timeline | release/use date evidence | treat as research signal; verify externally |
| `cross_section_contradiction` | Claims in different sections disagree | summary, experience, education or skills | surface both spans |
| `duplicate_content_signal` | Repeated text suggests template or copying | repeated spans | signal only; no misconduct inference |
| `misleading_keyword_overlap` | Keywords occur without supporting context | isolated skill terms | lower evidence quality, not a fraud finding |
| `ambiguous_claim` | Wording permits multiple interpretations | “familiar with”, unclear dates | abstain and ask for review |
| `insufficient_evidence` | Available text cannot determine consistency | missing dates or context | preserve unknown |
| `consistent_claims` | Available claims do not conflict | aligned spans and dates | no adverse action |

## Labeling requirements

Annotators must record the minimum evidence spans, relation (`contradicts`, `consistent`, `unknown`), category, ambiguity, external-verification requirement and review recommendation. A missing statement is not a contradiction. “Unusual” career history is not suspicious by itself. Inter-annotator disagreement must be retained and adjudicated before a record enters an evaluation set.

## Evaluation implications

Report contradiction precision, recall, false-positive rate, abstention coverage and category-level error analysis separately. Report unknown/ambiguous handling separately from contradiction detection. Never collapse `unknown` into negative labels.
