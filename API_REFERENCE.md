# API reference

The complete machine-readable contract is [docs/openapi.json](docs/openapi.json), and the grouped inventory is [API_ENDPOINTS.json](API_ENDPOINTS.json). The backend currently exposes 73 operations across 64 paths.

Core groups:

- `system`: `/health`, `/health/database`, and generated Swagger/ReDoc interfaces.
- `auth`: registration, login, refresh, logout, password change, profile, and administrator account status.
- `resumes` / `resume-skills`: candidate-owned multipart upload, download, extraction, skills, and deletion.
- `skills` / `jobs`: taxonomy lookup, employer job lifecycle, and JD requirement extraction.
- `matching` / `applications` / `rankings`: candidate matching/scoring, explicit resume-sharing applications, employer ranking, and review states.
- `anomalies` / `recommendations` / `skill-gaps`: review-required inconsistency, candidate-private recommendations, skill-gap confirmations, roadmaps, and progress.
- `dashboard`: candidate, employer, and operational administrator summaries.
- `reports`: role-scoped report generation, metadata retrieval, authorized download, and deletion.

All timestamps are ISO-8601 timezone-aware values. UUIDs identify resources. Paginated resources use `offset` (minimum 0) and `limit` with a route-specific maximum. The OpenAPI bearer scheme documents authentication; backend dependencies remain authoritative for role and object authorization.

Example report request:

```json
{"report_type":"candidate_dashboard","format":"pdf"}
```

Example candidate upload uses `multipart/form-data` with field `file`. Long-running model endpoints are synchronous local prototype calls; clients should show progress and timeout/retry conservatively.
