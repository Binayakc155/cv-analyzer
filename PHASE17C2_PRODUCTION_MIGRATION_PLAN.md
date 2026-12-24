# Phase 17C-2 — Production Migration Plan and Approval Checkpoint

Date: 2026-12-17  
Target: `cv-analyzer-ai` / `webmgxidfqqiviconzhg`  
Current production revision: `20261211_10`  
Prepared target revision: `20261211_11`

## Current decision

**NO-GO for production mutation.** The authorized host reported that the fresh
backup, disposable PostgreSQL 17 restore, and PostgreSQL 19-to-17 compatibility
restore completed successfully within the protected host-evidence scope. The
evidence JSON files remain ACL-protected from this managed agent, so those
results are recorded as host-reported rather than independently re-read here.
No production schema, data, Auth, Storage, SMTP, role, grant, or RLS mutation
has been performed.

## Phase 17C-1 acceptance review

Existing read-only evidence remains valid for the production inventory:

- PostgreSQL `17.12.0.002`, production revision `20261211_10`.
- 13 confirmed Auth users, 5 application users, 5 explicit Supabase identity
  links, 0 duplicate groups, and 0 broken application links.
- Production Storage inventory: 0 buckets and 0 objects.
- Local inventory: 76 resume files and 511 report files; these remain outside
  Supabase Storage.
- Existing local backup hashes remain recorded in
  `reports/phase17c_production_preparation_v1.json`; they are not a substitute
  for the fresh production backup.

The host-reported evidence records all of the following; retain the evidence
for the eventual approval checkpoint:

1. Production custom and schema-only dumps exist, are non-empty, readable by
   `pg_restore --list`, and have recorded SHA-256 hashes.
2. The isolated restore database is PostgreSQL 17 on `127.0.0.1:5433`, has the
   expected schema/inventory, and is removed after verification.
3. The synthetic rehearsal archive restores successfully, its checksum is the
   same before and after restore, and both generated databases are removed.
4. The PostgreSQL 19-to-17 compatibility result is explicit and was run against
   the protected local PostgreSQL 19 archive using PostgreSQL 17 restore
   utilities.

Run from an authorized host account; the output contains only counts, statuses,
sizes, hashes, and booleans:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\phase17c1_extract_sanitized_evidence.ps1
```

Do not paste environment-file contents or native PostgreSQL output into chat.

## Incremental schema operation

The reviewed additive migration is:

`evaluation/cloud_migration/phase17b0_email_auth_tokens_reconciliation.sql`

SHA-256: `AC8649EE67CADA47F5AE47A6F8CA518191A89F4A809186FE9A471794B515B9D5`

The authoritative Alembic revision is
`migrations/versions/20261211_11_email_auth_tokens.py`, down-revision
`20261211_10`. The production operation must be executed by the controlled
migration identity, not `cv_analyzer_app`, and only after the backup/quiet-window
gate is approved.

### Required preflight (read-only)

Confirm on the production target, without printing records:

- `current_database()` and `current_user` are the intended production target
  and controlled migration identity.
- `public.alembic_version` is exactly `20261211_10`.
- `public.email_auth_tokens` does not exist.
- `public.users` exists and is the referenced table.
- `cv_analyzer_app` exists, can log in, is not superuser, cannot create roles or
  databases, and does not have `BYPASSRLS`.
- No active local-auth rollback procedure is using production
  `email_auth_tokens` during the migration window.

### Approved mutation sequence, after separate production approval

1. Freeze writes and record the UTC start time; keep the application in its
   rollback mode until post-migration checks pass.
2. Reconfirm the fresh backup hashes and restore evidence.
3. In one controlled migration transaction, apply the reviewed additive DDL:
   create `public.email_auth_tokens`, its `user_id` foreign key with
   `ON DELETE CASCADE`, primary key, unique `token_hash`, five indexes, RLS,
   deny-by-default public/`anon`/`authenticated` grants, and the
   `cv_analyzer_app` backend-only policy/grants.
4. Update `public.alembic_version` from `20261211_10` to `20261211_11` only
   after the DDL succeeds. Do not stamp a failed or partial database.
5. Commit, then verify table definition, constraints, index definitions, RLS,
   policy, grants, row count, and revision. The expected initial row count is
   zero.
6. Run runtime read/write rollback-only checks as `cv_analyzer_app`; verify
   that public Data API roles cannot access the table and that no privilege
   permits schema changes.
7. Run the application authentication/session regression suite and the
   read-only identity reconciliation queries.
8. Remove the write freeze only after all gates pass.

If the active production architecture is confirmed to permanently exclude the
legacy local email-auth rollback path, the alternative is to defer this table
and keep production at `20261211_10`; that is a separately approved decision,
not an implicit omission. The current code still imports and uses
`email_auth_tokens` in `app/services/email_auth.py`, so deleting or omitting it
without a rollback-policy decision would break the explicit local-auth mode.

## Auth identity discrepancy gate

The current host report confirms 13 Auth users, 5 application users, 5 links,
4 valid mapped Auth users, 9 unmapped Auth users, 1 mapping without a current
Auth user, and zero duplicate groups. The orphan mapping must remain unchanged
and excluded from merge/cutover until its provider-subject provenance is
confirmed. The migration must not email-link or auto-link these identities.

Run a sanitized reconciliation that reports only counts:

- total Auth users by provider;
- mapped provider-subject count by provider;
- Auth subjects with no mapping;
- mapping subjects with no Auth user;
- duplicate subjects and duplicate application-user mappings;
- application users without a mapping;
- disabled application users with a mapping.

Resolve any mismatch by UUID/provider subject with an explicit owner decision.
Do not use email equality as a migration key, and do not change any existing
Auth or application record during this preparation phase.

The orphan investigation may report only provider, role, status, and dependent
record aggregates. Cross-project ownership and deleted-identity origin cannot
be proven from the current project alone. No obsolete local refresh sessions
are migrated; existing production Auth sessions remain governed by Supabase
Auth and are not copied into application tables.

Administrator handling remains database-controlled: preserve existing roles,
do not import the 214 local administrator records without provenance and owner
approval, and never grant administrator privileges through public registration
or email matching. The previously exposed server-only key must be revoked and
replaced before any production mutation.

## Storage and data plan

No production Storage migration is part of Phase 17C-2. Production Storage is
empty, while private resume/report binaries remain on the local filesystem.
The approved plan is:

- preserve the local filesystem as the rollback source;
- inventory file count, byte size, content hashes, ownership mapping, and
  restore paths without putting binaries in PostgreSQL or reports;
- design a separate private Storage bucket/RLS migration only after a privacy,
  retention, download-authorization, and rollback review;
- do not upload or delete files during this phase.

## Approval checkpoint

One explicit production execution approval is required after the following are
all available:

- sanitized fresh backup/restore summary and hashes;
- separate PostgreSQL 19-to-17 compatibility result;
- identity discrepancy reconciliation;
- orphan provider/role/status/dependent aggregate diagnostics and an explicit
  orphan disposition;
- private hosted Auth/SMTP/redirect snapshot;
- decision on keeping `email_auth_tokens` for local rollback;
- active-use/write-freeze confirmation;
- migration identity, runtime role, TLS CA, and rollback test confirmation.

Until then, production remains unchanged and the recommendation is **NO-GO**.
