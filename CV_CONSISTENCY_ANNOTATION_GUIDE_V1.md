# CV Consistency Annotation Guide V1

## Annotation goal

Describe relationships between claims and the evidence visible in the CV. The
task is not fraud detection and does not establish external truth, intent, or
identity. Every finding must retain both claims and their evidence references.

## Claim construction

Create atomic claims for employment periods, roles, education, certifications,
skills, projects, dates, and technology/version statements. Record section,
character offsets or reviewed excerpt, subject, predicate, normalized value and
temporal precision. Preserve qualification terms such as `intern`, `part-time`,
`consultant`, `currently`, `planned`, `familiar with`, and negation.

## Relation labels

- `entails`: claim B is supported by claim A under the stated context.
- `contradicts`: the claims cannot both hold under the stated precision/context.
- `consistent`: both claims can reasonably hold.
- `unknown`: evidence or conditions are insufficient.
- `not_comparable`: the claims do not describe comparable propositions.

Use `unknown` for approximate dates, missing context, ambiguous role scope,
uncertain technology availability, and cases requiring external verification.
Concurrent work, consulting, internships and career gaps are not contradictions
by default.

## Reason codes and review language

Use specific reason codes such as `date_conflict`, `duration_conflict`,
`role_conflict`, `credential_conflict`, `skill_scope_conflict`,
`technology_timeline`, `duplicate_or_stuffing`, `document_integrity`, or
`insufficient_evidence`. Write neutral notes: “date inconsistency,” “evidence
conflict,” or “human review required.” Never write “fake,” “fraud,” “dishonest,”
or “reject.”

## Annotation process

Annotate independently, preserve rationales and uncertainty, calculate
agreement by category, and adjudicate disagreements with a third reviewer or
approved lead. Keep benign counterexamples in every category. Freeze the test
set before model inspection and do not use model predictions to resolve labels.

## Evaluation priority

Report contradiction precision and recall, false-positive rate at a fixed review
budget, abstention coverage/precision, category breakdown, and separate missing
or ambiguous evidence performance. AI-authorship, duplicate similarity,
keyword density, parser metadata and external verification are separate signals;
none is a fraud label.
