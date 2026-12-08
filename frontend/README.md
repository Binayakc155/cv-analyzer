# CV Analyzer frontend

Phase 13B adds the professional public landing page, backend-integrated authentication, HttpOnly-cookie sessions, CSRF checks, server-side role routing, and account settings. Feature workflows remain separate from this phase.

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

Placeholder dashboard content is explicitly labelled and does not represent backend records. FastAPI authorization remains authoritative; middleware and client navigation are defense-in-depth and user-experience boundaries, not substitutes for backend checks. See [FRONTEND_AUTHENTICATION.md](FRONTEND_AUTHENTICATION.md) and [LANDING_PAGE.md](LANDING_PAGE.md).

## Phase 13A2 security status

The frontend audit initially reported 8 vulnerabilities. ESLint was safely updated from 8.57.1 to 9.39.5 because the installed Next ESLint configuration supports ESLint 9; the flat configuration was verified with lint and build checks. Three findings remain: Next/PostCSS requires a Next 16 major migration, and Zod requires a Zod 4 major migration. Neither was forced. See `reports/frontend_dependency_security_v1.json`.

## Phase 13B authentication status

The auth BFF integrates the existing FastAPI registration, login, refresh, logout, logout-all, password-change, `/auth/me`, and profile contracts. Access and refresh tokens are never returned to the browser application; they are kept in HttpOnly cookies. Candidate/employer registration does not allow arbitrary roles or administrator creation. The actual isolated-test-database HTTP verification is in `reports/frontend_authentication_verification_v1.json`. Playwright is not installed, so browser-level tests are not claimed.
