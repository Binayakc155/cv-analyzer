# Phase 17B-2 — Migration Readiness and Security Remediation

Date: 2026-12-16

## Decision

**NO-GO for production migration.** The PostgreSQL 17 rehearsal is suitable for continued review, but production cutover remains blocked by the clean-install Alembic defect, unresolved credential-file ACLs, incomplete definition-level parity evidence, and unverified Supabase-specific runtime behavior.

No existing PostgreSQL 19 database or Supabase database was modified during this phase.

## Evidence reused and collected

- PostgreSQL 17.12 on `127.0.0.1:5433` was previously verified.
- Fresh Alembic `upgrade head` reproduced the expected duplicate `refresh_sessions` failure.
- Snapshot baseline plus revisions `20261211_10` and `20261211_11` passed on disposable PostgreSQL 17, ending at 24 tables, 230 columns, 245 constraints, 92 indexes, 0 triggers, revision `20261211_11`.
- Reconciliation SQL for `email_auth_tokens` passed after making Supabase-role revokes conditional for standalone PostgreSQL.
- Runtime CRUD grants passed; runtime schema creation was denied.
- Backup/restore passed; 10 authentication regression tests passed.
- Current Supabase read-only catalog: 23 tables, 222 columns, 235 constraints, 85 indexes, 23/23 RLS-enabled, 23 policies, 0 public triggers, 0 public functions, Alembic `20261211_10`; `email_auth_tokens` is absent.

## Alembic remediation

The deterministic clean-install strategy is:

1. Preserve every applied migration and do not rewrite history.
2. Treat the reviewed schema snapshot as the clean-install baseline at `20261208_09`.
3. Apply `20261211_10` and `20261211_11` incrementally from that baseline.
4. Keep the ordinary historical chain for already-initialized databases.
5. Add a CI rehearsal that rejects a fresh direct `upgrade head` unless the baseline path is used.

This strategy was verified on disposable PostgreSQL 17. A direct clean chain still fails on duplicate `refresh_sessions`, so the production blocker remains open.

## Credential security

`.env.rehearsal.local` is ignored and untracked. Its ACL includes inherited modify access for `CodexSandboxUsers`, which is broader than required for a password-bearing file. `.env.cloud.runtime` is ignored, but `icacls` returned access denied; its ACL and owner are therefore **not verified**.

Remediation requires an explicitly approved host-side ACL operation: restrict each file to the owning user, SYSTEM and Administrators, remove inherited entries, and then re-run `icacls` and a non-secret readability check. No ACL mutation was performed.

## Supabase parity and security

The exact known object drift is the local-only `email_auth_tokens` table and its eight local-only columns. The cloud database is at revision `20261211_10`; the rehearsed target is at `20261211_11`. Supabase additionally provides managed roles/extensions and Auth/RLS context that standalone PostgreSQL 17 cannot reproduce.

The cloud database has RLS enabled on all 23 public tables. The existing security baseline also records zero unauthorized public grants and the previously observed leaked-password-protection advisor warning. These remain acceptance items, not reasons to weaken controls.

## Supabase-specific rehearsal plan

Before any production mutation, obtain approval for an isolated Supabase branch or equivalent non-production target. Use synthetic accounts only and test registration, confirmation, JWT/JWKS validation, transactional application-user provisioning, duplicate identity prevention, role authorization, cross-user isolation, recovery, runtime grants, synthetic UUID-preserving transfer, backup and rollback. No such cloud resource was created in this phase.

## Production migration outline

1. Freeze and checksum local backups.
2. Reconcile the Alembic baseline and obtain a clean PostgreSQL 17 rehearsal result.
3. Apply reviewed schema reconciliation to an isolated target.
4. Transfer approved synthetic/reference data with UUIDs preserved.
5. Validate foreign keys, unique constraints and sequences.
6. Provision a separate least-privilege runtime role with TLS verification.
7. Run RLS, authorization, application and model-regression suites.
8. Canary the runtime connection without changing the default database.
9. Cut over only after all gates pass; retain local PostgreSQL as rollback source.
10. Roll back by restoring the prior runtime configuration and local database, never by destructive cloud reset.

## Required approval/actions

- Approve host ACL remediation.
- Approve an isolated Supabase rehearsal target if one is desired; no paid resource is assumed.
- Review and approve the `email_auth_tokens` reconciliation decision.
- Resolve the Alembic clean-install strategy in version-controlled CI before production migration.

Final recommendation: **NO-GO for Phase 17B production migration; GO for remediation and approval-gated isolated rehearsal.**
