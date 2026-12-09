# Dashboard analytics — Phase 12K

The dashboard endpoints aggregate persisted PostgreSQL records and do not initialize ML models:

- `GET /api/v1/dashboard/candidate` — candidate-owned resume, extraction, skills, match, application, recommendation, skill-gap, roadmap, and inconsistency-review summaries.
- `GET /api/v1/dashboard/employer` — employer-owned job, application, ranking, and authorized-analysis aggregates.
- `GET /api/v1/dashboard/admin` — operational user/role, record-count, registry-availability, database, and audit summaries.

Optional `start` and `end` ISO-8601 query parameters apply UTC activity filters. Empty or unavailable values are represented as empty collections or null; the service does not invent metrics. Employer dashboards never include private learning-roadmap or recommendation content, and administrator dashboards are operational-only.

Dashboard values are research-system analytics, not hiring probabilities or automatic decisions. Candidate and employer access is rechecked through role and ownership dependencies on every request.

Phase 13G adds persisted status/category distributions, recent activity, job-level application summaries, ranking result-state summaries, report activity, audit distributions, and explicit `data_quality` flags. Frontend charts include accessible table alternatives and preserve null/unavailable states. No historical trend is synthesized from a single snapshot.
