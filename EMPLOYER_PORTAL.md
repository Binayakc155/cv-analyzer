# Employer portal — Phase 13D

The employer workspace is implemented under `frontend/src/components/employer/` and is backed by role-authorized FastAPI contracts.

## Routes

- `/employer` — persisted recruitment overview.
- `/employer/jobs` — employer-owned job CRUD, publication state, and review-required JD requirements extraction.
- `/employer/applications` — applications for employer-owned jobs.
- `/employer/ranking` — local ranking runs and results for active submitted applications.
- `/employer/review` — resume metadata, extraction evidence, download, and neutral inconsistency review after explicit application sharing.
- `/employer/analytics` — persisted employer dashboard analytics.
- `/employer/reports` — authorized JSON, PDF, and CSV employer analytics reports.

## Authorization boundary

FastAPI remains authoritative. Employer job access is restricted by `employer_id`. Resume review uses application-scoped endpoints and requires an active `submitted` application owned by the employer; withdrawn applications return unavailable authorization. Candidate recommendations, skill gaps, roadmaps, and private reports are not exposed to employers.

The Next.js same-origin BFF has a method-and-path allowlist and forwards server-held bearer credentials. Mutations require the existing CSRF check. It is not an unrestricted proxy.

## Interpretation limits

Ranking and match values are experimental research outputs, not hiring probabilities. Ranking states such as `evidence_review`, `not_reranked`, and `withdrawn` remain visible. Inconsistency flags are neutral observations requiring human verification and are not proof of fraud or automatic rejection. Missing data remains unavailable.

## Verification

The fictional PostgreSQL workflow is recorded in `reports/employer_portal_verification_v1.json`. Playwright/browser automation was not installed, so verification is HTTP/API and production-build based rather than a browser screenshot claim. Phase 13G analytics and professional report refinement is recorded in `ADVANCED_DASHBOARD_ANALYTICS.md`, `PROFESSIONAL_REPORT_GUIDE.md`, and the Phase 13G verification reports.
