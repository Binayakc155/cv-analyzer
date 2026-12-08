# Skill gap analysis

Phase 12J exposes:

- `POST /api/v1/skill-gaps/analyze`
- `GET /api/v1/skill-gaps`
- `GET /api/v1/skill-gaps/{analysis_id}`
- `PATCH /api/v1/skill-gaps/{analysis_id}/confirmations`

The service reuses `models/skill_gap_hybrid_v3/skill_gap.py` in its configured BERT mode, the possession and requirement context BERT checkpoints, the local skill engine, and canonical taxonomy. Outputs preserve mandatory, preferred, optional, not-required, review, matched, development-gap, and evidence-gap categories, together with resume/JD evidence spans and model provenance.

The model is explicitly `prototype_only: true` and `qualified: false`. The recorded synthetic evaluation had extraction precision 1.0, extraction recall 0.9625, requirement priority accuracy 0.760417, result accuracy 0.785417, macro F1 0.799404, and joint decision accuracy 0.7375; predefined quality gates failed. These metrics do not establish production or hiring reliability.

Missing resume evidence is not proof of missing competence. Aspirational and negated claims are not confirmed possession. Optional and not-required requirements are not learning gaps. No overall skill-gap score is invented, and results do not modify match scores, rankings, recommendations, or application decisions.

Candidates may record `confirm_learning_need`, `already_possessed`, `uncertain`, or `decline_optional`. Confirmations are persisted separately from immutable model prediction content and are not independently verified.
