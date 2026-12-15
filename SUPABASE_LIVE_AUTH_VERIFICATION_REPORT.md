# Phase 16E.3B — Live Supabase Authentication Verification

Status: **blocked for current target-scope acceptance; Phase 16B-3 cloud run passed**

Phase 16E.3C local-target audit confirms the local `supabase_identity_links` table exists at Alembic head `20261211_11` with zero rows. Local-target live fixtures were not created because the previously exposed Auth Admin key is revoked/rotation-required and no replacement key is present locally.

The replacement-key local runner is now available, but its live Auth request was blocked by the managed execution environment before any fixture mutation. See `reports/supabase_local_auth_verification_v1.json`.

The generated Phase 16B-3 report contains actual live Supabase Auth evidence.
That run created five fictional Auth fixtures, verified the BFF and mappings,
and cleaned them up. However, its runtime setup explicitly selected
`DATABASE_TARGET=cloud`, and the report records `cv_analyzer_app` as the
connected database role. Therefore it proves Supabase Auth plus the scoped
cloud PostgreSQL runtime, not Supabase Auth plus the current local PostgreSQL
target requested for this environment.

The actual `.env.cloud.auth-admin` file is now absent and the temporary
fixtures were removed. No new live tests were run because the credential is no
longer available and repeating the cloud run would not resolve the target-scope
mismatch.

## Unblocked evidence

- Frontend: `http://127.0.0.1:13002` responded HTTP 200.
- Backend: `http://127.0.0.1:8002/health` responded HTTP 200.
- CSRF endpoint: HTTP 200.
- Invalid login probe: HTTP 401.
- Supabase JWKS: HTTP 200 with an ES256 key, verified by the user-run preflight.
- Focused local authentication tests: 10 passed.
- Phase 16B-3 live cloud-auth suite: passed according to its generated report.
- Phase 16B-3 runtime target: cloud `cv_analyzer_app`, not local PostgreSQL.
- Google OAuth: disabled.
- Local authentication fallback: disabled in the Supabase launcher.

## Current-target checks

The following remain unverified for Supabase Auth with local PostgreSQL:

- Candidate and employee Auth user creation.
- Application-user creation and explicit subject mappings.
- Valid Supabase login and JWT verification.
- Candidate/employee protected-route authorization.
- Unmapped and disabled identity rejection.
- Refresh rotation and provider logout invalidation.
- Fixture cleanup and session revocation.

## Credential security action

The Auth Admin secret was included in the user-provided example-file content
and is therefore exposed. Revoke/rotate that key in the Supabase dashboard
before using Auth Admin again. Do not reuse the exposed value.

## Secure setup required

Create the ignored file `.env.cloud.auth-admin` locally with:

```text
SUPABASE_URL=https://webmgxidfqqiviconzhg.supabase.co
SUPABASE_AUTH_ADMIN_KEY=<paste a server-only sb_secret_ key or legacy service_role JWT locally>
```

Do not paste the key into chat, a command line, a report, frontend code, or any
`NEXT_PUBLIC_*` variable. The existing wrapper
`setup_supabase_auth_phase16b3.ps1` and `scripts/phase16b3_auth_acceptance.py`
read that file without printing the value.

After the file is created, run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup_supabase_auth_phase16b3.ps1
```

The operation must be run only against fictional accounts and must remove the
temporary credential file after successful cleanup. If the key is unavailable,
all dependent tests remain pending.

## Acceptance decision

Phase 16E.3B is **not accepted for the current Supabase Auth + local
PostgreSQL target**. The prior cloud-target live run passed its listed checks,
but target equivalence has not been demonstrated.
