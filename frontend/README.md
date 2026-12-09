# CV Analyzer frontend

Phase 13C adds the candidate portal on top of the Phase 13B professional landing page and HttpOnly-cookie authentication. Candidate feature requests go through a strict same-origin BFF allowlist; the browser never receives bearer tokens.

## Local setup

```powershell
cd frontend
Copy-Item .env.example .env.local
npm.cmd install
npm.cmd run dev
```

Set `BACKEND_API_BASE_URL` and `FRONTEND_ORIGIN` in `.env.local` for the Next.js server-side authentication layer. `NEXT_PUBLIC_API_BASE_URL` remains available for the public health client. Only non-secret URLs belong in this file.

## Verification commands

```powershell
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run build
```

## Structure

- `src/app` — App Router pages and route-group layouts.
- `src/components/ui` — accessible, reusable UI primitives styled with Tailwind tokens.
- `src/components/layout` — responsive shell, navigation, and theme controls.
- `src/lib/api` — typed request/error foundation and health queries based on `docs/openapi.json`.
- `src/providers` — TanStack Query and theme providers.

Candidate portal pages now use actual backend records and explicit loading, error, empty, stale, and review-required states. FastAPI authorization remains authoritative; middleware, the BFF allowlist, and client navigation are defense-in-depth and user-experience boundaries, not substitutes for backend checks. See [FRONTEND_AUTHENTICATION.md](FRONTEND_AUTHENTICATION.md), [LANDING_PAGE.md](LANDING_PAGE.md), and `../reports/candidate_portal_verification_v1.json`.

## Phase 13A2 security status

The frontend audit initially reported 8 vulnerabilities. ESLint was safely updated from 8.57.1 to 9.39.5 because the installed Next ESLint configuration supports ESLint 9; the flat configuration was verified with lint and build checks. Three findings remain: Next/PostCSS requires a Next 16 major migration, and Zod requires a Zod 4 major migration. Neither was forced. See `reports/frontend_dependency_security_v1.json`.

## Phase 13B authentication status

The auth BFF integrates the existing FastAPI registration, login, refresh, logout, logout-all, password-change, `/auth/me`, and profile contracts. Access and refresh tokens are never returned to the browser application; they are kept in HttpOnly cookies. Candidate/employer registration does not allow arbitrary roles or administrator creation. The actual isolated-test-database HTTP verification is in `reports/frontend_authentication_verification_v1.json`.

## Phase 13C candidate portal status

Candidate routes include `/candidate`, `/candidate/resumes`, `/candidate/skills`, `/candidate/jobs`, `/candidate/matching`, `/candidate/recommendations`, `/candidate/applications`, `/candidate/review`, `/candidate/gaps`, `/candidate/roadmap`, `/candidate/reports`, and `/candidate/settings`. The portal uses real backend responses, bounded query keys, explicit invalidation after mutations, loading/error/empty states, and review notices. Resume upload accepts the backend-supported PDF, DOCX, and TXT formats; OCR is not claimed. Live upload, duplicate detection, offline extraction, persisted extraction/skills, deletion, and logout verification is recorded in `../reports/candidate_portal_verification_v1.json`.
## Phase 13D employer portal

Employer routes include `/employer`, `/employer/jobs`, `/employer/applications`, `/employer/ranking`, `/employer/review`, `/employer/analytics`, `/employer/reports`, and `/employer/settings`. They use actual employer-owned jobs, applications, ranking results, shared resume evidence, neutral anomaly signals, persisted analytics, and protected reports. Resume review is application-scoped and is denied after withdrawal or to another employer. See `../EMPLOYER_PORTAL.md` and `../reports/employer_portal_verification_v1.json`.
## Phase 13E administrator portal

Administrator routes include `/admin`, `/admin/users`, `/admin/health`, `/admin/models`, `/admin/audit`, and `/admin/reports`. The portal uses actual operational aggregates, bounded account management, live readiness checks, sanitized registry/runtime metadata, audit summaries, and operational-only reports. It never exposes private candidate content or secrets. Backend role checks, explicit BFF allowlisting, HttpOnly cookies, and CSRF protections remain authoritative. See `../ADMINISTRATOR_PORTAL.md` and `../reports/administrator_portal_verification_v1.json`.
## Phase 13F AI visualization status

Shared visualization components now support entity offsets, skill evidence, matching breakdowns, ranking states, neutral employment timelines, recommendation evidence, skill-gap confirmations, roadmap progress, and sanitized model transparency. They preserve unavailable values and review/prototype limitations. See `../AI_VISUALIZATION_GUIDE.md`, `../EXPLAINABLE_AI_INTERFACES.md`, and `../reports/ai_visualization_verification_v1.json`.

## Phase 13G analytics and reports

Candidate, employer, and administrator overview pages now render actual persisted dashboard aggregates with Recharts and accessible data-table alternatives. The shared report manager supports the backend's existing report types, authorized source selection, PDF/JSON/CSV selection, report history, stale indicators, protected downloads, and deletion confirmation. See `../ADVANCED_DASHBOARD_ANALYTICS.md`, `../PROFESSIONAL_REPORT_GUIDE.md`, and `../reports/dashboard_analytics_verification_v2.json` / `../reports/report_generation_verification_v2.json`.

## Phase 13H final integration

The dedicated Playwright harness runs Chromium on ports 13000/18000, prepares only fictional `phase13h-` records in `cv_analyzer_test`, and cleans them afterward. The final suite passed 6/6 tests, covering responsive public UI, candidate workflows, employer ranking/shared review, administrator operational pages, route boundaries, secure cookies, report download, and screenshots. See `../FRONTEND_ACCEPTANCE_REPORT.md`, `../FRONTEND_TESTING_GUIDE.md`, `../UI_UX_AUDIT.md`, and `../reports/frontend_final_verification_v1.json`. Browser evidence is local Chromium integration evidence, not production readiness.
