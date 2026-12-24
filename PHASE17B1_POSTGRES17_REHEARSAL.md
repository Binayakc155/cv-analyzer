# Phase 17B-1 — Isolated PostgreSQL 17 Migration Rehearsal

Date: 2026-12-16  
Scope: disposable PostgreSQL 17 rehearsal only. PostgreSQL 19, Supabase, and active application configuration were untouched.

## Result

**Isolated rehearsal GO; production migration NO-GO.** PostgreSQL 17.12 authenticated on port 5433. The snapshot-baseline and incremental migration paths passed. The historical clean Alembic path failed on the expected duplicate `refresh_sessions` table, confirming the blocker. No production migration is approved.

## Evidence

- TCP `127.0.0.1:5433`: passed.
- PostgreSQL 17.12 version query: passed.
- `.env.rehearsal.local`: present, ignored, untracked, five required variables; values were loaded only into child-process environments.
- Custom-format backup and restore: passed into a disposable PostgreSQL 17 database.
- Authentication regression subset: **10 passed**.
- Disposable databases created: `phase17b1_fresh_20261216`, `phase17b1_incremental_20261216`, `phase17b1_reconcile_20261216`, `phase17b1_restore_20261216`; all were removed after testing.

## Migration results

1. Fresh `alembic upgrade head`: **failed as expected** at duplicate `refresh_sessions`; this reproduces the historical clean-install issue.
2. Loaded the reviewed schema snapshot at revision `20261208_09`, then ran `20261211_10` and `20261211_11`: **passed**.
3. Final rehearsal catalog: PostgreSQL 17.12, 24 tables, 230 columns, 245 constraints, 92 indexes, 0 user triggers, Alembic `20261211_11`.
4. The proposed `email_auth_tokens` reconciliation SQL initially failed because standalone PostgreSQL lacks Supabase roles `anon` and `authenticated`. It was corrected to revoke those roles conditionally and then **passed**.

## Security results

- `cv_analyzer_app` received only the intended table CRUD grants for the token table.
- Schema creation privilege for the runtime role: **denied**.
- RLS/policy behavior: partial standalone verification. The standalone server does not reproduce Supabase roles and Auth context; this difference is documented and requires Supabase-target verification later.
- Synthetic application identity provisioning through the live application was not executed; only schema and privilege rehearsal was performed.
- The rehearsal credential was never printed or committed.
- Windows ACL output shows inherited modify access for the sandbox group on `.env.rehearsal.local`; review and tighten this before production use. No ACL was changed.

## Remaining blockers

- Production Supabase schema definition-level parity still requires a final catalog diff.
- The clean-install path needs the approved baseline strategy; old migrations must not be edited or blindly stamped.
- Supabase-specific Auth roles, RLS claims, Data API behavior, pooling, and identity provisioning require a separate non-production cloud rehearsal.
- Runtime environment ACL needs remediation.

The isolated rehearsal supports the baseline strategy, but Phase 17B production migration remains **NO-GO** pending explicit approval.
