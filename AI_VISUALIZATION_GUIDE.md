# AI Visualization Guide

Phase 13F adds presentation-only explainability surfaces to the existing candidate, employer, and administrator portals.

## Data sources

- Resume entities come from authorized `ExtractionRead.extracted_data.entities` and `extracted_text`. Each span is checked for numeric bounds; overlaps are omitted from the text layer and retained as a review note.
- Skill evidence comes from `getResumeSkills` and preserves the backend status, evidence object, and evidence count. The UI does not infer proficiency.
- Match explanations come from `MatchRead.output.weighted_score`, including feature values, `available_weight`, unresolved requirements, matched IDs, and review lists. Null values remain unavailable.
- Recommendation cards use persisted recommendation output and show the existing 25% weighted-skill/75% rescaled frozen-SBERT configuration without recomputing rounded values.
- Employment timelines use persisted anomaly `employment_records`, claimed/calculated durations, dates, and findings. Missing dates are not inferred.
- Skill-gap and roadmap views use the existing model prediction, candidate confirmation, knowledge-graph sequence, and progress mutation APIs.
- Employer ranking uses persisted ranking result positions, scores, output states, and provenance. Unranked rows remain visible as not ranked.
- Administrator transparency uses sanitized component evidence from `reports/model_runtime_verification_v1.json` and dependency warnings. Model files are not loaded by the page.

## Interpretation rules

These interfaces are explanations of stored research-system evidence, not independent model explanations. Scores are not hiring probabilities; inconsistency observations are not fraud findings; skill-gap output remains `prototype_only` and `qualified: false`; roadmap progress is candidate-reported and does not verify mastery.

The UI distinguishes runtime integration verification from synthetic validation, synthetic held-out testing, and real-world performance. The available Phase 12B evidence is fictional short-text runtime verification; real-world performance remains unverified.

## Accessibility and privacy

Components use semantic headings, tables, labels, details/summary disclosure, progressbar labels, keyboard-capable buttons, text labels alongside color, and responsive list fallbacks. Resume text is rendered as React text, never unsanitized HTML. Candidate data is requested only through existing ownership/share-authorized APIs, and administrator surfaces remain operational-only.

Playwright is not installed in this environment, so no browser screenshots or visual browser verification are claimed.
