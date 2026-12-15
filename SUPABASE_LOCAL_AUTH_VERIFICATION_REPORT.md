# Phase 16E.3C — Supabase Auth with Local PostgreSQL

Status: **ACCEPTED for Supabase Auth integration with local PostgreSQL**.

The previously exposed `sb_secret_...` value was not reused. The replacement key validated successfully through the non-mutating probe (HTTP 200), and the temporary admin file was removed after fixture cleanup.

Security audit evidence:

- Tracked files matching a full `sb_secret_...` value: 0.
- Git history commits matching `sb_secret_`: 0.
- Tracked files with sensitive names: 0.
- No cloud database write or migration was performed in Phase 16E.3C.
- The live runner completed against local PostgreSQL. Fictional Auth/application fixtures and sessions were created, tested and removed.
- Local Alembic head is `20261211_11`; the local PostgreSQL check found `public.supabase_identity_links` present with `0` rows.

The local-only preflight is implemented in `setup_supabase_auth_local_verification.ps1`. It requires `AUTH_PROVIDER_MODE=supabase`, `DATABASE_TARGET=local`, the approved project URL, a publishable key, a loopback `DATABASE_URL`, verified HTTPS JWKS with ES256, and the local `supabase_identity_links` table. It rejects cloud database targets and does not use the administrator credential as an application key.

## Required local setup

1. Revoke the exposed Supabase Auth Admin key and create a replacement server-only key in the Supabase Dashboard.
2. Create ignored `.env.cloud.auth-admin` locally:

```text
SUPABASE_URL=https://webmgxidfqqiviconzhg.supabase.co
SUPABASE_AUTH_ADMIN_KEY=<paste-the-new-key-locally>
```

3. Configure the existing publishable key locally in the normal environment file. Never place the admin key in frontend variables.
4. Run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup_supabase_auth_local_verification.ps1
```

## Acceptance matrix

| Area | Result | Evidence |
|---|---|---|
| Credential exposure containment | PASS with rotation required | Example sanitized; no tracked full secret or matching history commit |
| Local database target enforcement | READY | Script rejects non-loopback `DATABASE_URL` and any `CLOUD_DATABASE_URL` |
| JWKS/TLS preflight | READY | Script requires HTTP 200 and ES256; TLS verification is not disabled |
| Local identity mapping table | PASS | Local PostgreSQL check: table present; mapping rows: 0; Alembic head `20261211_11` |
| Candidate/employee live login | PASS | Auth Admin and password login succeeded |
| JWT, mapping, roles, protected API | PASS | ES256 verification, local mappings and BFF routes passed |
| Refresh/logout/CSRF/fallback rejection | PASS | Rotation, logout, disabled/unmapped rejection and CSRF passed |
| Runtime CRUD/RLS | PASS | `cv_analyzer_app`, DML, RLS, FK/unique and rollback checks passed |
| Cleanup | PASS | Auth fixtures, local fixtures, sessions and admin file removed |

The earlier Phase 16B-3 live results were cloud-target evidence. This Phase 16E.3C run independently establishes the local PostgreSQL target. Email verification and password recovery remain deferred.

Run the dedicated live runner from normal Windows PowerShell, where Supabase HTTPS connectivity has already been verified. The old exposed key's revocation must be confirmed in the Dashboard before retrying.

The non-mutating probe returned `status=probe_passed; http_status=200; safe_code=ok; exception_type=none`.

Supabase's current API-key documentation confirms that modern `sb_secret_...` keys must be sent on `apikey` and are not JWTs; the existing request does that. Legacy `service_role` JWTs additionally use `Authorization: Bearer`. Therefore the observed 401 is consistent with the replacement key being invalid, disabled, from another project, or not an Auth Admin-capable secret; it is not evidence of a missing Bearer header.

Guarded host command:

```powershell
& .\.venv\Scripts\python.exe -m scripts.supabase_local_auth_live_verification --probe; if ($LASTEXITCODE -eq 0) { & .\.venv\Scripts\python.exe -m scripts.supabase_local_auth_live_verification }
```
