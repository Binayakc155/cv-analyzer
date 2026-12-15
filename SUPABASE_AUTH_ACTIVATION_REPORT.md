# Phase 16E.3 — Supabase Authentication Activation Report

Status: **Supabase-auth demo active; live account acceptance pending**

## Completed

- Reused the existing Supabase BFF, JWT verifier, identity mapping and role authorization.
- Added `start_supabase_auth.ps1` as a dedicated activation launcher.
- The launcher imports ignored runtime/auth environment files only into the current process.
- It requires Supabase mode explicitly and rejects local-mode fallback.
- It validates HTTPS project configuration, issuer, JWKS URL and an ES256 JWKS key.
- It keeps Google OAuth disabled.
- It preserves the existing local PostgreSQL target and does not run migrations.
- It checks the backend/frontend ports before starting either process.

## Verification

- User-run PowerShell JWKS preflight: HTTP 200, ES256 available.
- Focused local authentication tests: 10 passed.
- Launcher PowerShell syntax: validated.
- Backend health endpoint: HTTP 200 on port 8002.
- Frontend login route: HTTP 200 on port 13002.
- CSRF endpoint: HTTP 200.
- Invalid login probe: HTTP 401, confirming the request reached the active Supabase-auth path and did not silently fall back to local authentication.
- Live valid Supabase login, registration, mapping and role tests: not yet run by this execution.
- No claim of live authentication success is made.

## Remaining gate

The launcher has now been run successfully from a normal Windows PowerShell
host. It stops before starting if configuration, CA certificate, JWKS, or ports
are invalid.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\start_supabase_auth.ps1
```

After startup, live testing still requires isolated fictional Auth accounts and
explicit identity mappings. No real accounts should be used.

Supabase guidance used for the activation checks:

- https://supabase.com/docs/guides/auth/jwts
- https://supabase.com/docs/guides/auth/sessions
- https://supabase.com/docs/guides/auth/passwords
