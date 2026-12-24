# Phase 17B-2A — Migration Blocker Fixes

Date: 2026-12-16

## Result

**GO for the isolated PostgreSQL 17 clean-install procedure. NO-GO for production migration.**

No PostgreSQL 19 database or Supabase production database was modified.

## Implemented fix

Changed `migrations/versions/20261208_02_auth_sessions.py`.

Revision `20261208_01` creates the current ORM metadata, including `refresh_sessions`. Revision `20261208_02` previously attempted to create the same table unconditionally. The revision now:

- detects an existing `refresh_sessions` table;
- validates the exact required column set;
- validates the required refresh-session indexes;
- returns only after structural validation succeeds;
- raises a clear error for partial or incompatible objects;
- retains the original table-creation path when the table is absent.

This preserves migration history and does not silently skip an incompatible object.

## PostgreSQL 17 verification

Using disposable databases on `127.0.0.1:5433`:

- PostgreSQL version: 17.12
- Reviewed schema snapshot loaded at revision `20261208_09`
- Clean-install baseline plus Alembic upgrade to head: **passed**
- Final catalog: 24 tables, Alembic `20261211_11`
- Incremental `20261211_10` → `20261211_11`: previously passed in Phase 17B-1 and retained as evidence
- `email_auth_tokens` reconciliation: previously passed after conditional Supabase-role handling
- Backup/restore and runtime privilege tests: previously passed
- Focused auth regression: **10 passed, 0 failed**

Disposable databases were removed after verification. No credentials or connection strings were recorded.

## Schema evidence

The existing Supabase read-only catalog remains 23 tables, 222 columns, 235 constraints, 85 indexes, 23/23 RLS-enabled tables and revision `20261211_10`. The rehearsed application schema at revision `20261211_11` contains the expected local-only `email_auth_tokens` table and eight related columns. Supabase-managed roles, `auth.uid()` context, Data API exposure and hosted Auth cannot be reproduced by standalone PostgreSQL.

Normalized object-definition hashes were not retained by the earlier rehearsal, so complete hash parity is still pending an explicitly retained-manifest run.

## Minimal ACL remediation commands

These commands are prepared but were not executed. Run them in an elevated PowerShell only after confirming the exact file paths. They retain the owner, SYSTEM and Administrators full control, remove inheritance, and grant the current user read access. They do not print file contents.

```powershell
$files = @('.env.rehearsal.local', '.env.cloud.runtime')
foreach ($file in $files) {
  $resolved = (Resolve-Path -LiteralPath $file).Path
  icacls $resolved /inheritance:r
  icacls $resolved /grant:r "${env:USERNAME}:(R)" 'SYSTEM:(F)' 'BUILTIN\Administrators:(F)'
  icacls $resolved /remove:g 'CodexSandboxUsers'
}
```

The current evidence is that `.env.rehearsal.local` is ignored/untracked but has inherited modify access for `CodexSandboxUsers`; `.env.cloud.runtime` is ignored but ACL inspection returned access denied. Therefore ACL remediation remains a manual, approval-gated action.

## Remaining blockers

- Retain and compare complete normalized object manifests for clean and incremental schemas before production approval.
- Review whether `email_auth_tokens` remains required alongside Supabase Auth; no production cloud change was applied.
- Verify Supabase-specific roles, RLS claims and runtime grants in an approved isolated cloud target.
- Remediate and re-verify credential-file ACLs.

Final decision: **isolated migration fix verified; production migration NO-GO pending the blockers above.**
