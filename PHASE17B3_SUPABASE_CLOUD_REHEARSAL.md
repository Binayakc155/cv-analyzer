# Phase 17B-3 — Isolated Supabase Cloud Integration Rehearsal

Date: 2026-12-16

## Current state

Phase 17B-2C local snapshot rehearsal is accepted within its verified scope. The isolated project is reachable and the application schema is present at revision `20261211_11`.

No production mutations, PostgreSQL 19 changes, active-application connection changes, or real-user data changes were performed. The live Auth/application integration remains **BLOCKED** because protected runtime credentials are not readable by this execution environment.

## Read-only organization and cost check

- Supabase organization was found through the connected management tools.
- Existing production project `cv-analyzer-ai` is `ACTIVE_HEALTHY`, PostgreSQL 17.12, region `ap-northeast-1`.
- A new project quote for the organization returned `$0/month` through the available cost check. Supabase quotas and availability can still change at creation time; creation must stop if the platform requests a nonzero charge confirmation.
- The approved rehearsal project `cv-analyzer-ai-rehearsal` was created with ref `klwxduuedqjeuiilorgm`, status `ACTIVE_HEALTHY`, and PostgreSQL `17.12.0.009`.

## Credential ACL approval

Current findings:

- `.env.rehearsal.local`: ignored and untracked; inherited modify access includes `CodexSandboxUsers`.
- `.env.cloud.runtime`: ignored; ACL inspection currently returns access denied.

The following elevated PowerShell commands are prepared but not executed:

```powershell
$files = @('.env.rehearsal.local', '.env.cloud.runtime')
foreach ($file in $files) {
  $resolved = (Resolve-Path -LiteralPath $file).Path
  icacls $resolved /inheritance:r
  icacls $resolved /grant:r "${env:USERNAME}:(R)" 'SYSTEM:(F)' 'BUILTIN\Administrators:(F)'
  icacls $resolved /remove:g 'CodexSandboxUsers'
  icacls $resolved
}
```

Retained access: current Windows user read, SYSTEM full control, and local Administrators full control. Removed access: inherited permissions and the `CodexSandboxUsers` group. This does not display file contents and may require an Administrator PowerShell.

Approval was received, but host execution policy blocked the ACL command. Manual elevated execution is still required.

## Proposed isolated project setup

After approval, create `cv-analyzer-ai-rehearsal` in the existing organization, only if the platform continues to quote zero cost. Use PostgreSQL 17 in `ap-northeast-1` to match production compatibility. Do not import production data or Auth identities.

The rehearsal environment will use separate migration and runtime credentials, TLS verification, a bounded session pool, synthetic accounts, and an explicit `DATABASE_TARGET=cloud-rehearsal` guard. The production project remains untouched.

## Rehearsal test matrix

Read-only verification evidence for the rehearsal project:

- Project `ACTIVE_HEALTHY`; PostgreSQL `17.12.0.009`.
- Migrations `rehearsal_baseline_20261211_10` and `rehearsal_incremental_20261211_11` are recorded.
- 24 tables, 230 columns, 245 constraints, 92 indexes and 37 foreign keys.
- RLS is enabled on all 24 public tables; 23 public policies are present.
- Anon/authenticated public table grants counted: 0.
- `supabase_identity_links` and `email_auth_tokens` exist and contain zero rows.
- Local focused authentication/database regression: `10 passed`.

Not executed or not evidenced in this run: live Auth account creation/login, email confirmation/recovery, JWT exchange through the application, FastAPI runtime-role connection, browser flow, synthetic data migration, backup/rollback, and cleanup of live Auth fixtures. These require the protected rehearsal credential files and host-side application startup.

Security advisor result: one informational `RLS enabled no policy` finding for `public.alembic_version`; this should remain migration metadata and must not be “fixed” by weakening application-table RLS.

## Decision

The schema rehearsal is **PASS within the verified read-only scope**. Full Phase 17B-3 is **BLOCKED**, and production migration remains **NO-GO**, until the host-side live Auth/application tests are executed with the protected credentials and their sanitized results are captured.
