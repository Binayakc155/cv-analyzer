# Phase 17B-0 — Migration Blocker Resolution

Date: 2026-12-15  
Scope: local remediation artifacts and read-only verification only. Existing Supabase and local application databases were not modified.

## Result

**NO-GO for Phase 17B execution.** The blocker resolution is prepared, but an isolated PostgreSQL 17 rehearsal could not be executed because this host has no Docker, Supabase CLI, or `psql` executable. No production-cloud mutation is authorized by this report.

## Exact current difference

The live catalogs show:

- Local PostgreSQL 19.0, `cv_analyzer`, `cv_analyzer_app`, Alembic `20261211_11`.
- Supabase PostgreSQL 17.12, Alembic `20261211_10`.
- Local has 24 public tables; cloud has 23.
- The only table absent from cloud is `email_auth_tokens`.
- `email_auth_tokens` has eight columns: `id`, `user_id`, `purpose`, `token_hash`, `email_key_hash`, `expires_at`, `used_at`, and `created_at`.
- Local has 230 public columns and cloud has 222; the eight-column difference is exactly explained by that table.
- Local has 37 foreign keys and cloud has 36; the extra foreign key is `email_auth_tokens.user_id → users.id`.
- Local has 92 `pg_indexes` entries and cloud has 85. The count difference is not treated as an exact index mapping because catalog-generated constraint indexes and naming differ; the machine-readable report marks the count drift and requires definition-level matching before apply.
- Both catalogs report zero user triggers.

The cloud catalog has the expected `learning_roadmaps` table; it is not missing. No functions were changed or created by this audit.

## Alembic baseline strategy

The old revision chain is preserved. No applied revision is edited or stamped.

The deterministic clean-install strategy is:

1. Treat the reviewed schema snapshot as a new clean-install baseline artifact, generated from the intended ORM schema and explicitly pinned to the approved target revision.
2. Keep historical revisions for existing installations and use a baseline branch only for fresh PostgreSQL 17 installs.
3. Add a compatibility gate that compares the live catalog against the baseline manifest before marking the database ready.
4. Apply only forward migrations after the baseline. For the current local/cloud state, the only proposed forward change is revision `20261211_11` for `email_auth_tokens`.
5. Verify that a fresh install at the baseline plus revision 11 equals an incremental install from `20261211_10` plus revision 11.

The existing migration chain is not clean-install safe because revision 01 creates fields that later revisions add. The repair must therefore be a separately reviewed baseline, not an edit to old revisions and not a blind `stamp head`.

## Email token table assessment

`email_auth_tokens` is used by the local email verification/password recovery implementation (`app/services/email_auth.py`, related routes and migration 11). It stores hashes, not raw tokens, and its rows are protected by backend-only grants/RLS. It is not Supabase Auth's internal token store, but it remains part of the current application architecture unless email flows are deliberately redesigned.

Recommendation: retain it in the intended cloud application schema and apply it as a reviewed forward migration after the baseline decision. Do not remove its functionality or substitute direct access to `auth.*`.

## Proposed reconciliation migration

Review-only SQL is at `evaluation/cloud_migration/phase17b0_email_auth_tokens_reconciliation.sql`. It is not executed and is intentionally not presented as a production-safe final migration until the target role, policy names, and baseline are approved.

## PostgreSQL 17 compatibility

Static inspection found ordinary UUID, JSON/JSONB, `timestamptz`, foreign keys, indexes, defaults, and PL/pgSQL constructs. No PostgreSQL-19-only syntax was identified in the inspected migrations. PostgreSQL 17 compatibility is favorable but not proven until the isolated target executes the full baseline and migration. PostgreSQL's migration guidance requires dump/restore, upgrade, or logical replication for major-version migration; direct restoration over the existing Supabase database is prohibited.

## Runtime role and RLS plan

- Migration identity: separate controlled administrator, used only for staged schema work.
- Runtime identity: `cv_analyzer_app`, no superuser, no `BYPASSRLS`, no role/database/schema creation.
- FastAPI must use TLS-verified session pooling/direct TLS and bounded application pooling.
- Public `anon`/`authenticated` grants remain denied for private application tables unless an explicitly reviewed Data API flow requires them.
- RLS remains enabled; no permissive policies are introduced to make migration pass.
- Candidate ownership, active application sharing, withdrawal revocation, and administrator privacy remain authorization boundaries.

## Environment security

The `.env.cloud.runtime` file is unreadable by the current audit process due to a Windows ACL/permission failure. No ACL was changed. The safe remediation is for the file owner to grant the intended local user read access, keep the file outside Git, and verify with a sanitized key-name/permission check. Do not copy the value into reports or command-line arguments.

The cloud security advisor currently reports leaked-password protection disabled. That is an Auth setting and requires a separate approved dashboard change; it was not modified here.

## Identity provisioning

Keep `supabase_identity_links`. Provisioning must be provider-subject based and transactional: verify the JWT and email confirmation, resolve the immutable subject, create a default candidate application user/profile only when no mapping exists, then insert a unique mapping. Employer/admin roles require controlled provisioning and cannot come from public registration or email matching.

## Rehearsal status

Read-only local and cloud catalog comparisons passed. PostgreSQL 17 execution is **BLOCKED/NOT RUN** because no isolated PostgreSQL 17 runtime tool is installed. No claim of clean-install parity is made.

## Required next actions before GO

1. Provide an isolated PostgreSQL 17 runtime (Docker, CI runner, or approved disposable server).
2. Run the baseline and migration 11 in that isolated target.
3. Export definition-level columns, constraints, indexes, functions, triggers, RLS, grants, and row-count manifests from both rehearsal paths.
4. Review and approve the proposed SQL and whether local email-auth tokens belong in the cloud schema.
5. Rehearse runtime privileges and identity provisioning with fictional records only.
6. Approve a separate non-production Supabase migration window; do not use the existing project yet.
