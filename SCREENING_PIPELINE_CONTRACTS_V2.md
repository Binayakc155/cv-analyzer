# Screening Pipeline Contracts V2

The primary contracts are typed dataclasses in
`evaluation/phase14d/src/phase14d/contracts.py`.

`StructuredResume` and `StructuredJob` preserve IDs, raw research text,
available structured fields and evidence. Missing education, certification,
experience or project evidence is `null`/empty, not a negative label.

`FeatureVector` contains versioned components in the fixed order:

`lexical_similarity`, `semantic_similarity`, `mandatory_skill_coverage`,
`preferred_skill_coverage`, `experience_relevance`, `education_relevance`,
`certification_relevance`, `project_relevance`, `occupational_relevance`,
`evidence_quality`, `ambiguity_indicator`.

`ScreeningResult` contains score, nullable rank, status, component values,
matched/missing/uncertain evidence, provenance, review state and abstention
reason. A score is an experimental 0–1 signal, never a probability of hiring.

Required invariants:

- unavailable component values remain `null`;
- fusion reports the available weight and whether it renormalized;
- every ranked result remains review-required in this prototype;
- a missing score never receives a fabricated rank;
- automatic rejection is always false;
- provenance identifies the engine and feature versions.

