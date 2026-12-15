# Phase 16E.2 — Supabase Authentication Restoration Report

Status: **PowerShell preflight passed; activation still gated**

This phase was performed read-only. No authentication provider, database schema,
user account, credential, AI model, or application feature was modified.

## Connectivity evidence

- DNS for `webmgxidfqqiviconzhg.supabase.co` resolved to Cloudflare addresses.
- The project root returning HTTP 404 is an HTTP application response and must not be classified as a connectivity failure.
- The corrected preflight uses only `https://webmgxidfqqiviconzhg.supabase.co/auth/v1/.well-known/jwks.json`.
- User-run PowerShell preflight: HTTP 200 and `ES256` signing key confirmed.
- The available Python virtual environment failed with `WinError 10013` while opening the HTTPS socket.
- The available Node runtime failed to complete the same JWKS request.
- The earlier manual Windows curl/JWKS result supplied by the user is not reproduced by the permitted Python/Node runtimes here.
- TLS certificate validation was not disabled or bypassed.

## Configuration audit

The repository contains the required Supabase configuration variables and an
ignored cloud OAuth environment file. The available environment files were
inspected by variable name only; secret values were not read or printed.

The current default remains `AUTH_PROVIDER_MODE=local` in application defaults.
Supabase mode was not activated because the Python and Node runtime checks did
not establish connectivity in this execution environment. The successful
PowerShell result alone does not prove that the backend and Next.js runtimes
can reach Supabase.

The runtime environment file `.env.cloud.runtime` exists but cannot be read by
the current process due to Windows file permissions. No permission changes were
attempted.

## Database and identity mapping

Migration `20261211_10` exists locally and defines `supabase_identity_links`
with:

- provider-subject uniqueness;
- application-user uniqueness;
- a foreign key to `users.id`;
- an application-user index;
- RLS and restricted backend grants in the migration body.

Cloud migration state was not reverified during this run because the required
network path was unavailable. Existing reports record prior cloud application,
but those reports are historical evidence rather than new verification.

## Authentication readiness

The existing architecture can be restored without a rewrite:

- Supabase JWT/JWKS verification is implemented.
- Supabase email/password sign-in is implemented in the BFF.
- Refresh and logout routes exist.
- Token-hash email confirmation and recovery routes exist.
- Application roles remain database-controlled.
- Identity links are explicit and do not use email-only linking.
- HttpOnly cookies, same-origin BFF routing, and CSRF checks are preserved.
- Google OAuth remains disabled unless separately enabled.

Live registration, login, refresh, logout, mapping, authorization, and cleanup
were not claimed because connectivity was unavailable.

## Verification results

- Focused local authentication tests: 10 passed.
- Python virtual-environment JWKS check: failed with local socket permission error (`WinError 10013`).
- Node.js JWKS check: failed before receiving an HTTP response.
- Corrected PowerShell preflight syntax: passed.
- User-run corrected PowerShell preflight: passed, HTTP 200, ES256 present.
- No cloud authentication test was run.
- No Supabase setting was changed.
- No real or fictional cloud account was created.
- No credential was exposed.

## Restoration plan

1. Resolve runtime HTTPS access for the Python and Node processes, or run the runtime checks from the same unrestricted Windows shell where PowerShell/curl succeeds.
2. Run the supplied preflight script from the project root.
3. Confirm the backend and frontend use the same Supabase project variables.
4. Keep Google OAuth disabled.
5. Verify the identity-link migration and cloud baseline read-only.
6. Create isolated fictional Auth fixtures only through an official Auth Admin path.
7. Run live sign-in, refresh, logout, role, disabled-user, unmapped-user, and cleanup tests.
8. Activate Supabase mode only in a dedicated cloud-demo launcher.
9. Keep local authentication as the explicit rollback mode until acceptance passes.

## Security requirements

Use only a publishable key in frontend/server BFF configuration. Never place a
service-role or secret key in browser-exposed variables. Keep application roles
in the protected application database, not editable Supabase user metadata.

Supabase documents PKCE for server-side email flows, JWKS verification for JWTs,
and single-use refresh-token rotation:

- https://supabase.com/docs/guides/auth/passwords
- https://supabase.com/docs/guides/auth/jwts
- https://supabase.com/docs/guides/auth/sessions

## Required manual action

From a normal Windows PowerShell session with outbound HTTPS permitted, run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\\setup_supabase_auth_restoration.ps1
```

Do not paste credentials into chat. The script reports only sanitized status.
