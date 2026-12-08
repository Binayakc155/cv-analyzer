# Explainable AI Interfaces

The CV Analyzer uses evidence-oriented interface explanations rather than unsupported post-hoc claims.

## What is shown

- Entity spans show the original extracted text, category, offsets, source, and evidence excerpts.
- Skill tables show canonical identifiers, backend evidence states, counts, and expandable evidence objects.
- Match views show the persisted weighted feature fusion output, available weight, null components, matched requirements, unresolved requirements, model disagreement, provenance, and review flags.
- Ranking views show actual positions or `Not ranked`, experimental scores, match scores when returned, and state filters.
- Inconsistency views show employment records and neutral findings such as date inconsistency, duration discrepancy, or insufficient evidence.
- Recommendation views show persisted relevance fields, matched skills, model version, stale state, and the configured fusion warning.
- Skill-gap views separate model predictions from candidate decisions: `confirm_learning_need`, `already_possessed`, `uncertain`, and `decline_optional`.
- Roadmap views show only returned knowledge-graph stages, prerequisites, objectives, and candidate-reported status.
- Administrator model views show sanitized architecture/version/runtime evidence, dependencies, runtime timing when recorded, dataset type, compatibility warnings, and qualification limitations.

## What is deliberately not claimed

The application does not claim SHAP or LIME explanations, causal explanations, confidence calibration, proficiency percentages, hiring probabilities, fraud detection, verified skill absence, verified mastery, or real-world model performance. A null component is not a zero. A missing resume span is not proof that a skill is absent. Experimental scores and synthetic calibration outputs require human review.

All mutations continue through the existing authenticated FastAPI API and same-origin BFF. Visual components cannot bypass candidate ownership, employer active-application sharing, administrator operational scope, CSRF checks, stale-result rules, or model abstention behavior.
