# Frontend integration preparation

The future Next.js client should use the backend base URL configured by environment (local default `http://127.0.0.1:8000`) and the contract in `docs/openapi.json` or `API_REFERENCE.md`. CORS must list the local frontend origin in `CORS_ORIGINS`; wildcard credentialed CORS is rejected in production.

Authentication flow: register candidate/employer, login, keep the access token in memory where practical, use the refresh token only through `/api/v1/auth/refresh`, rotate it on every refresh, and call logout/logout-all when leaving a session. Never place database credentials or JWT signing secrets in browser code.

Candidate UI states should represent upload/extraction as pending, completed, failed, or OCR-required; show review-required notices for NER, matching, inconsistency, recommendation, skill-gap, roadmap, score, and ranking outputs. Treat `qualified: false`, `prototype_only`, `stale`, `evidence_review`, and `not_reranked` as explicit states, not errors to hide.

Employer UI must only show candidate details returned after an active application/share authorization. Withdrawn applications should invalidate cached private analysis/report views. Administrator UI is operational-only and must not request private candidate resumes, recommendations, or roadmaps.

Resume upload is multipart under `/api/v1/resumes/upload`. Lists use `offset` and bounded `limit` parameters. Reports are downloaded from authorized `/api/v1/reports/{report_id}/download` responses, never from storage paths. Handle 401 by re-authentication, 403 by permission messaging, 404 without leaking object existence, 409 for stale/revoked analyses, and 422 for validation/model processing failures.
