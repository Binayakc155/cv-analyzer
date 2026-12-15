# Supabase Auth Integration Plan V1

## Status

Phase 16B is implemented as an opt-in backend integration, but not accepted for
cutover. `AUTH_PROVIDER_MODE=local` remains the default and the existing
Argon2id/JWT/rotating-refresh implementation remains unchanged.

## Current architecture audit

- `users.id` is the application identity primary key. Candidate and employer
  profiles reference it through their existing relationships.
- Local registration creates only candidate or employer accounts. Administrator
  creation is controlled and is not available through public registration.
- Local passwords use `pwdlib` Argon2id. Access tokens are short-lived HS256
  application JWTs with issuer, audience, type, `jti`, `iat`, `nbf`, `exp` and
  optional session ID claims.
- Refresh tokens are rotated and only SHA-256 token hashes are stored in
  `refresh_sessions`. Logout, logout-all, password change and disabled-account
  handling revoke local sessions.
- FastAPI authorization resolves the application `User` row and then checks the
  database role. The Next.js BFF stores tokens in HttpOnly cookies and preserves
  CSRF and same-origin checks.

## Implemented Supabase mode

When `AUTH_PROVIDER_MODE=supabase`, a bearer token is verified against the
project issuer and audience. Asymmetric signing keys are resolved from the
project JWKS endpoint with a bounded cache. Legacy HS256 tokens are validated
through Supabase Auth's `/auth/v1/user` endpoint only when a publishable key is
configured; the application never accepts or stores the Supabase shared secret.

The verified `sub` is resolved through `supabase_identity_links`. The local
database remains the only source of candidate, employer and administrator role,
status and profile relationships. Missing mappings, disabled users, anonymous
tokens, invalid signatures, expired tokens, wrong issuer/audience and unsupported
algorithms fail closed.

Local password endpoints are rejected while Supabase mode is selected so the
application cannot silently mix two authentication systems.

## Deliberately deferred

The current frontend BFF remains on the local token contract. Supabase client
installation, browser session storage, email delivery, OAuth providers and
production cutover are not part of this implementation. Supabase refresh and
sign-out must be owned by an approved Supabase client flow before cutover; the
FastAPI adapter does not accept browser refresh tokens.

## Configuration

Use the new variables in `.env.example` only in an ignored local environment
file. Do not put publishable or secret keys in tracked files, and never put a
service-role key in frontend configuration.

Required in Supabase mode: `AUTH_PROVIDER_MODE`, `SUPABASE_PROJECT_REF`,
`SUPABASE_URL`, `SUPABASE_ISSUER`, `SUPABASE_JWKS_URL` and
`SUPABASE_JWT_AUDIENCE`. The default mode remains `local`.

## Phase 16B-2 BFF integration

The Next.js same-origin BFF now branches explicitly on the server-only
`AUTH_PROVIDER_MODE`. In Supabase mode it performs password sign-in, refresh
token rotation and current-session sign-out against the Supabase Auth REST
API, then sends only the access token to FastAPI for explicit application-user
mapping. Access and refresh tokens remain HttpOnly cookies; the publishable
key is never read by browser code. There is no silent fallback to local auth.

Supabase registration and “sign out all local sessions” remain intentionally
unavailable until the approved identity-provisioning and session-control
workflow is selected. The default local flow is unchanged.
