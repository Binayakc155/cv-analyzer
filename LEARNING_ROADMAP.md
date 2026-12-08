# Personalized learning roadmap

Phase 12J exposes:

- `POST /api/v1/skill-gaps/{analysis_id}/roadmap`
- `GET /api/v1/learning-roadmaps`
- `GET /api/v1/learning-roadmaps/{roadmap_id}`
- `PATCH /api/v1/learning-roadmaps/{roadmap_id}/items/{item_id}`

Roadmaps are generated only from candidate-confirmed learning needs. The local curated graph contains 18 skills and 12 prerequisite edges. The engine validates the graph for cycles, orders prerequisites deterministically, removes duplicates, skips candidate-confirmed possession, and uses an explicit unknown-skill fallback. Prerequisites are suggestions for review, not assertions that the candidate lacks them.

Roadmap stages include canonical skill, priority, objective, curated practice project, prerequisite relationships, review state, and candidate-reported progress (`not_started`, `in_progress`, `completed`). Completion means candidate-reported progress and does not update resume evidence or prove mastery. No courses, prices, durations, certifications, or external providers are invented.

Roadmaps and confirmations are candidate-private. Employers and administrators do not receive automatic access to private learning histories or self-assessments. Resume/job/model version changes mark analyses and roadmaps stale.
