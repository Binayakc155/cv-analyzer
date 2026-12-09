# Advanced Dashboard Analytics — Phase 13G

Phase 13G extends the existing PostgreSQL-backed dashboards without adding synthetic trends or unsupported hiring metrics.

## Data sources

- Candidate analytics aggregate the authenticated candidate's resumes, extraction records, persisted skill evidence, non-stale match results, published-job recommendations, applications, skill-gap results and confirmations, roadmaps, and inconsistency reviews.
- Employer analytics aggregate employer-owned jobs, applications, ranking runs/results, non-stale match results, and reports owned by that employer. Candidate-private recommendations, skill gaps, roadmaps, and unrelated resume content are excluded.
- Administrator analytics aggregate role/status counts, resume processing states, total jobs/applications, administrator operational report metadata, audit action/resource summaries, database readiness, and sanitized model registry availability.
- Optional `start` and `end` query parameters apply UTC timestamp filters to supported activity records. The response records the applied filters.

## Frontend presentation

The shared analytics components use Recharts with visible table alternatives, responsive containers, keyboard-compatible native controls, light/dark semantic tokens, loading/error/empty states, and accessible labels. Null and unavailable values are not converted into zero. A zero count remains a real zero.

Displayed charts include skill categories, application/job lifecycle, ranking result states, account roles/statuses, resume processing, roadmap progress, and report format activity. No conversion rate, recruitment efficiency, candidate quality, proficiency percentage, or historical trend is inferred.

## Authorization and interpretation

FastAPI role and object authorization remains authoritative. The frontend only displays data returned by the authorized API/BFF. Ranking and match values are experimental review signals, not hiring probabilities or automatic decisions. Inconsistency observations require human verification and are not fraud findings. Skill-gap output remains prototype-only and `qualified: false`.

