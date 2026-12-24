# Phase 17B-2C — Snapshot-Based Migration and Supabase Rehearsal

Date: 2026-12-16

## Local result

**GO for the validated snapshot-based PostgreSQL 17 rehearsal path. NO-GO for production migration.**

The historical direct Alembic chain is retained unchanged and documented as unsupported for clean initialization because it contains multiple duplicate operations. The previously added validation change to `20261208_02` was reverted; historical migration files are now preserved.

## Supported initialization procedure

1. Restore the reviewed schema-only baseline at revision `20261211_10`.
2. Verify the baseline object inventory and retained SHA-256 evidence.
3. Record the baseline revision only after that verification; do not blindly stamp an arbitrary database.
4. Apply `20261211_11` incrementally.
5. Verify tables, columns, constraints, indexes, sequences, functions, triggers, permissions and RLS before use.

Disposable PostgreSQL 17.12 execution passed:

- Baseline upgrade `20261208_09 → 20261211_10`: passed.
- Incremental upgrade `20261211_10 → 20261211_11`: passed.
- Baseline schema dump retained before cleanup.
- Final schema dump retained before cleanup.
- Both disposable databases were removed only after dumps and hashes were validated.

Retained hashes:

- `schema_baseline_20261211_10.sql`: `3ECA1F26B95A6DD897E9FABB40B9E5BB6C02542E749B6C44E2F3449D1E822571`
- `schema_final_20261211_11.sql`: `5F074961A481B8DE1BF20ABE3185F764C042237E3604845C6F081D799EF9FDA6`

The hashes differ as expected because `email_auth_tokens` is added by `20261211_11`.

## Supabase production comparison

The existing Supabase project was inspected read-only. It remains at 23 tables, 222 columns, 235 constraints, 85 indexes, 23/23 RLS-enabled public tables and Alembic `20261211_10`. The known application difference is the local final `email_auth_tokens` table and its eight columns. Supabase-managed roles, `auth.uid()` claims, Data API exposure, hosted Auth and pooler behavior require a separate cloud rehearsal and were not changed.

## ACL approval required

The prepared remediation removes inherited permissions, retains only the current owner read access plus SYSTEM and Administrators full control, and does not print file contents:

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

This was not executed. It requires your explicit approval and likely an elevated PowerShell window, especially for `.env.cloud.runtime`, whose ACL currently returns access denied.

## Isolated Supabase rehearsal requirements

Do not create the suggested project yet. Manual setup would require a separate free-tier project named `cv-analyzer-ai-rehearsal`, a separate migration/runtime identity, TLS verification, synthetic Auth accounts only, and an explicit environment with `DATABASE_TARGET=cloud-rehearsal`. The rehearsal matrix should cover baseline restoration, incremental migration, managed roles, RLS isolation, registration/confirmation/login, JWT validation, identity provisioning, role authorization, recovery, Data API exposure, FastAPI pooler behavior, synthetic UUID-preserving transfer, backup and rollback.

## Decision

Local snapshot strategy: **GO**. Production migration and cloud rehearsal: **NO-GO pending ACL approval, retained object-level comparison, and approval to create the isolated Supabase project.**
