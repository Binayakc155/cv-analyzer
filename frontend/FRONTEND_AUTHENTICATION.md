# Frontend authentication — Phase 13B

The browser talks to same-origin Next.js route handlers under `/api/auth`. Those handlers call the FastAPI authentication contract and keep access and refresh JWTs in `HttpOnly`, `SameSite=Lax` cookies. The browser never receives token JSON and no token is written to `localStorage`, `sessionStorage`, or a public environment variable.

## Session lifecycle

- Registration accepts only candidate or employer input, registers through FastAPI, then follows the supported login contract.
- Login establishes cookies; `/api/auth/me` restores the user after reload and refreshes an expired access token once.
- Refresh rotates the backend refresh session and issues a new CSRF token. Logout, logout-all, and password change revoke sessions through FastAPI.
- A process-local client refresh promise coordinates concurrent refresh calls. Invalid sessions are cleared without infinite retry loops.

State-changing BFF requests require a readable CSRF cookie, matching `x-csrf-token` header, and an allowed same-origin `Origin`. Set `FRONTEND_ORIGIN` explicitly behind a reverse proxy.

## Role protection

`src/middleware.ts` calls FastAPI `/api/v1/auth/me` before candidate, employer, and administrator page requests. It can rotate a valid refresh session and set replacement cookies. The client `ProtectedShell` mirrors the verified role for navigation UX; it is not a security boundary. FastAPI remains authoritative for protected resources.

## Supported account actions

The UI includes candidate/employer registration, login, session restoration, logout, logout-all, supported profile updates, and password change. Email verification, password reset, account deletion, employer verification, and administrator self-registration are not implemented because the backend contract does not provide them.

## Local configuration

```text
BACKEND_API_BASE_URL=http://127.0.0.1:8000
FRONTEND_ORIGIN=http://127.0.0.1:3000
```

Use HTTPS in deployed environments so cookies are marked `Secure`. Do not place database credentials or `JWT_SECRET_KEY` in frontend configuration.

## Limitations

Production deployment still requires HTTPS, reverse-proxy origin review, distributed rate limiting, and operational logging that excludes credentials and personal data. Playwright is not installed, so Phase 13B verification used actual HTTP integration against the isolated PostgreSQL test database; no browser test is claimed.

