# Frontend integration preparation

The future Next.js client should use the backend base URL configured by environment (local default `http://127.0.0.1:8000`) and the contract in `docs/openapi.json` or `API_REFERENCE.md`. CORS must list the local frontend origin in `CORS_ORIGINS`; wildcard credentialed CORS is rejected in production.

Authentication flow (Phase 13B): the browser uses same-origin Next.js `/api/auth` route handlers. The handlers forward to FastAPI, keep access/refresh tokens in HttpOnly SameSite cookies, rotate refresh sessions through `/api/v1/auth/refresh`, and require a CSRF header for cookie-authenticated state changes. The browser never receives or persists JWTs. `src/middleware.ts` verifies protected page roles with FastAPI `/api/v1/auth/me`; backend authorization remains authoritative.

Candidate UI states should represent upload/extraction as pending, completed, failed, or OCR-required; show review-required notices for NER, matching, inconsistency, recommendation, skill-gap, roadmap, score, and ranking outputs. Treat `qualified: false`, `prototype_only`, `stale`, `evidence_review`, and `not_reranked` as explicit states, not errors to hide.

Employer UI must only show candidate details returned after an active application/share authorization. Withdrawn applications should invalidate cached private analysis/report views. Administrator UI is operational-only and must not request private candidate resumes, recommendations, or roadmaps.

Resume upload is multipart under `/api/v1/resumes/upload`. Lists use `offset` and bounded `limit` parameters. Reports are downloaded from authorized `/api/v1/reports/{report_id}/download` responses, never from storage paths. Handle 401 by re-authentication, 403 by permission messaging, 404 without leaking object existence, 409 for stale/revoked analyses, and 422 for validation/model processing failures.

Phase 13A2 verified the live browser-to-backend foundation: `/health` returns liveness and `/health/database` returns readiness when the local PostgreSQL configuration is available. The frontend does not contain database credentials, JWT signing secrets, or persisted browser tokens. The current local backend uses a development-only configuration fallback when `DATABASE_URL` is empty and the scoped test URL is present; production deployments must provide an explicit `DATABASE_URL`.

Phase 13B verified candidate registration, session restoration, role isolation, refresh rotation, duplicate and invalid-login handling, CSRF rotation, logout-all, secure cookie attributes, and post-logout session rejection through a live Next.js production server and the isolated `cv_analyzer_test` database. Playwright is not installed; HTTP integration results are recorded in `reports/frontend_authentication_verification_v1.json`.
