# Frontend architecture — Phase 13A

The frontend is a Next.js App Router application under `frontend/` with strict TypeScript. It is separated from the Python backend and uses `NEXT_PUBLIC_API_BASE_URL` for the non-secret API origin.

## Boundaries

- `src/app` owns routes, route-group layouts, metadata, and page composition.
- `src/components` owns reusable presentation and layout primitives.
- `src/lib/api` owns HTTP transport, status-aware errors, health queries, and query-key conventions.
- `src/providers` owns TanStack Query and theme context.
- `src/features` is reserved for feature slices added after the foundation; no feature workflow is claimed complete here.

The backend contract is the source of truth: `docs/openapi.json`, `API_ENDPOINTS.json`, and `API_REFERENCE.md`. Authentication now integrates only the existing FastAPI endpoints through same-origin Next.js route handlers; no token is persisted in browser storage. Password reset and email verification remain deferred.

## Route foundations

`/` is the public landing page, `/login` is a clearly marked authentication placeholder, `/candidate` is the candidate workspace preview, `/employer` and `/admin` provide visual role-oriented shells, and `/health` is a live backend connectivity view. These route layouts do not enforce authorization.

## Phase 13B authentication boundary

The public landing page and `/login`/`/register/*` pages integrate with the existing FastAPI auth contract through same-origin Next.js route handlers. Access and refresh JWTs are HttpOnly cookies; CSRF is checked for cookie-authenticated mutations; `src/middleware.ts` verifies protected page roles with FastAPI `/api/v1/auth/me`. The client guard supports navigation UX only. Password reset and email verification remain deferred.
## Phase 13E administrator portal boundary

Administrator routes are `/admin`, `/admin/users`, `/admin/health`, `/admin/models`, `/admin/audit`, and `/admin/reports`. They use typed API functions and the explicit same-origin BFF allowlist. Backend role checks remain authoritative. The administrator surface is operational-only: aggregate counts, account status controls, live readiness metadata, sanitized model/runtime metadata, bounded audit summaries, and operational reports are allowed; private candidate content, credentials, tokens, model weights, and unrestricted data access are not.
## Phase 13F visualization boundary

Shared AI visualization components live under `src/components/visualizations/ai-visualizations.tsx`. They accept actual API payloads, preserve null/stale/review states, validate offsets, and render escaped text. They are presentation-only: scoring formulas, model loading, authorization, candidate sharing, and confirmation/progress mutations remain backend/API responsibilities.

## Phase 13G dashboard and report boundary

Role dashboards consume only their authorized aggregate API responses. Shared analytics components render actual numeric values with table alternatives and never calculate unsupported trends or decisions. `ReportManager` selects supported report types/formats and authorized source identifiers, while download/delete actions remain backend-authorized through the same-origin BFF.

## Phase 13H integration boundary

The final frontend is verified locally through Playwright using dedicated ports and fictional isolated-database fixtures. Candidate, employer, administrator, public, and BFF/auth route groups are covered by the production build and browser acceptance suite. Playwright is an integration check, not an authorization layer: backend role checks, application-scoped sharing, CSRF, and BFF method/path allowlists remain authoritative. Chromium-only screenshots and route checks do not claim cross-browser, real-device, load, or production readiness.
