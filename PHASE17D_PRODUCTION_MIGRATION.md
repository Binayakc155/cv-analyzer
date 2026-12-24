# Phase 17D — Production Migration Package

Generated: 2026-12-17  
Decision: **NO-GO — preparation only; no production mutation authorized**

Target: original Supabase project `cv-analyzer-ai` (`webmgxidfqqiviconzhg`)  
Source: local PostgreSQL 19.0 `cv_analyzer`  
Source revision: `20261211_11`  
Destination revision: `20261211_10` → `20261211_11`

## Completed preparation

- Reused the accepted host-reported production and local backup evidence,
  PostgreSQL 19→17 restore evidence, and schema comparison result.
- Ran the local-only manifest generator against the loopback PostgreSQL source.
- Captured 24 source tables, revision `20261211_11`, and 1,452 users without
  recording row values, emails, UUIDs, passwords, or private paths.
- Captured aggregate storage integrity results without uploading files.
- Added offline package validation and approval-gated execution/rollback
  wrappers.
- Preserved the existing Supabase Auth, BFF, HttpOnly cookie, CSRF, identity
  mapping, role, RLS, and human-review boundaries.

Evidence: `reports/phase17d_migration_plan_v1.json`,
`.tmp/phase17d/migration_manifest_v1.json`, and
`reports/phase17d_package_validation_v1.json`.

## Source inventory

The local manifest records these actual aggregate counts:

| Item | Count |
|---|---:|
| Application users | 1,452 |
| Candidate profiles | 698 |
| Employer profiles | 540 |
| Local identity mappings | 2 |
| Resumes | 325 |
| Resume files on disk | 76 |
| Reports | 487 |
| Report files on disk | 511 |
| Refresh sessions | 1,753 |
| Local email-auth tokens | 0 |

The complete per-table row-count manifest is machine-readable and contains no
private row values.

## Storage findings

The current implementation stores resumes and reports on the local filesystem
under `.data/resumes` and `.data/reports`; it does not use Supabase Storage.

- Resume storage: 76 files, 290,919 bytes; 72 database references resolve,
  253 of 325 references are missing, and 4 files are unreferenced.
- Report storage: 511 files, 3,170,262 bytes; all 487 database references
  resolve, with 24 unreferenced files.
- Resume content has 2 duplicate hash groups; report content has 1 duplicate
  hash group. These are review signals, not automatic deletion instructions.
- Production Storage was previously reported empty. No bucket or object was
  created, and no file was uploaded.

Storage migration is blocked until missing resume references, ownership,
private bucket policies, plan capacity, checksum verification, and rollback
are explicitly resolved.

## Ordered migration design

### 1. Final security gate

Revoke and replace the previously exposed server-only Auth key. Load the
replacement only from a protected ignored environment file. Preserve TLS
`verify-full`, the validated CA, and the existing ACLs. Do not place a secret
key in frontend or `NEXT_PUBLIC_` configuration.

### 2. Consistent source snapshot

Create a fresh protected backup, establish a write freeze or consistent source
snapshot, and verify archive checksum/readability before mutation. The accepted
PG19→PG17 evidence is reused unless freshness or integrity fails.

### 3. Schema migration

Using a separate migration identity, apply the reviewed additive
`evaluation/cloud_migration/phase17b0_email_auth_tokens_reconciliation.sql`
transaction against the original project. It creates `email_auth_tokens`, the
foreign key, unique constraint, five indexes, RLS, deny-by-default public
access, and the scoped backend policy. Verify the object definitions before
recording Alembic `20261211_11`. Never drop or replace `public`.

### 4. Business data merge

Use dependency-aware insertion order from the protected manifest. Preserve
UUIDs where there is no conflict. Existing production rows win. A primary-key,
unique-key, or foreign-key conflict aborts the transaction and is written only
as an aggregate conflict report until an explicit owner decision resolves it.
Never overwrite or discard conflicting rows silently.

All Python business-data merge code must use the shared
`scripts.phase17d_migration_adapters.adapt_jsonb`/`adapt_values` path for
JSONB columns. The isolated rehearsal uses this path for `jobs.extraction_data`
and the approval-gated production package validates that the same adapter is
present. No production data merge is implemented or executed by the current
wrapper.

The import includes the application tables listed in the Phase 17D request,
but authentication-related tables are handled separately. `refresh_sessions`
and expired/local email tokens are excluded. Existing production Auth users,
identity links, and records are preserved.

### 5. Controlled activation

Use [PHASE17D_ACCOUNT_ACTIVATION.md](PHASE17D_ACCOUNT_ACTIVATION.md). Importing
application records does not activate accounts. Do not create Auth users in
bulk, do not copy password hashes without compatibility proof, do not reactivate
disabled users, and do not grant administrator access automatically.

### 6. Storage

Do not upload the current local files until the missing-reference and ownership
review passes. If separately approved, create private buckets and policies,
upload only verified owned files through supported Storage APIs, compare
checksums, update references transactionally, and retain the local source for
rollback.

### 7. Verification and cutover

Verify row counts, constraints, foreign keys, sequences, RLS, grants, runtime
role restrictions, identity mapping, disabled-account rejection, cross-user
denial, protected workflows, logout, and session handling. Then request a
separate application cutover approval.

## Conflict and identity policy

The production read-only report contains 13 Auth users, 5 application users,
5 identity links, 4 valid mapped Auth users, 9 unmapped Auth users, and one
active candidate mapping whose provider subject has no current Auth user. That
orphan has one candidate profile dependent row and one identity-link dependent
row. It is preserved and quarantined; cross-project or deleted-identity origin
cannot be proven from the current project alone.

The local 214 administrator records are not automatically activated. The 1,448
users without source provenance are migrated only as explicitly approved
application records; they are not automatically turned into Auth accounts.

## Prepared commands

Local-only manifest and package validation:

```powershell
& .\.venv\Scripts\python.exe .\scripts\phase17d_prepare_manifest.py
& .\.venv\Scripts\python.exe .\scripts\phase17d_validate_package.py
```

Plan-only production wrapper:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\phase17d_execute_production.ps1 -PlanOnly
```

The guarded mutation command is intentionally not authorized or executable as
part of this phase. After the package is approved, the operator checkpoint is:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\phase17d_execute_production.ps1 -ApproveProductionExecution -ConfirmProductionTarget
```

It currently stops at the final operator gate rather than mutating production.

## Rollback package

Database rollback uses the fresh protected archive and a newly generated
disposable restore target; never restore over an existing database. Auth
rollback requires session revocation and a separately reviewed user operation.
Storage rollback requires deleting only objects created by the migration from a
protected object manifest; local files remain the source of truth until that
operation is accepted. Application rollback restores the prior environment,
revision, and BFF configuration only after database verification.

Plan-only rollback command:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\phase17d_rollback_production.ps1 -PlanOnly
```

## Remaining blockers

### Accepted security rehearsal

The host-side Phase 17D security rehearsal is accepted within its disposable
PostgreSQL 17 scope. Evidence in
`reports/phase17d_security_rehearsal_v1.json` confirms:

- 24 public tables and 24 RLS-enabled tables.
- 23 policies.
- Zero unauthorized anon/authenticated or service-role table grants.
- Runtime role login enabled, with superuser, BYPASSRLS, CREATEDB, and
  CREATEROLE disabled.
- Runtime schema CREATE and Alembic DML denied; authorized users SELECT is
  available.
- The runner-created disposable database existed and was removed.
- No production mutation, credential, or application row was recorded.

The isolated merge rehearsal is therefore no longer blocked on the security
replay. Its functional evidence remains valid: JSONB adaptation, UUID-preserving
merge, idempotency, rollback, foreign-key integrity, provider-subject conflict
rejection, and refresh-session exclusion passed.

### Final production readiness checklist

- The corrected read-only conflict scanner now reuses the Phase 17C connection
  and configuration helpers, including the local password fallback and the
  production `verify-full` CA path. Focused regression coverage passed.
- The storage recovery inventory found zero hash-and-size recovery candidates
  for the 253 missing resume references. No file operation was performed.
- Key preflight confirmed the local server-only key file is ignored/untracked
  and uses a modern secret-key format. The replacement Auth Admin request
  returned HTTP 200, and the operator confirmed dashboard deletion of the
  exposed `sb_secret_GTm…` key. Independent revocation verification remains
  unavailable without probing the revoked key, which is intentionally not
  attempted; retain dashboard confirmation as the security record.
- The authorized host conflict scan completed read-only with zero primary-key
  overlaps and zero unique-key overlaps. The local-only `email_auth_tokens`
  table remains the sole source-only table.
  The merge rehearsal and security replay are complete; no production write
  has occurred.

1. **BLOCKED — revocation evidence:** key replacement is verified, but
   revocation is operator-confirmed rather than independently verified. Retain
   dashboard/audit evidence and do not test the revoked key.
2. **BLOCKED — orphan identity:** one active candidate mapping has no matching
   current Auth user and has dependent candidate/profile mapping rows. Preserve
   it, quarantine it, and obtain an explicit provider-subject provenance and
   disposition decision; do not delete, merge, recreate, or link by email.
3. **BLOCKED — resume files:** 253 of 325 local resume references are missing,
   with zero recoverable hash/size matches. Recover them from an authorized
   protected source or explicitly quarantine the dangling references before
   Storage migration.
4. **BLOCKED — Storage:** production Storage is still unprovisioned for this
   migration. Approve a private bucket/policy design, capacity check, ownership
   review, checksum manifest, transactional reference update, and object-level
   rollback plan.
5. **BLOCKED — hosted Auth/email:** capture the current production Auth,
   SMTP/Brevo, site URL, redirect allowlist, email confirmation/recovery, rate
   limit, and leaked-password-protection configuration. No setting change is
   authorized by this checklist.
6. **BLOCKED — migration authorization:** confirm the final data-transfer
   scope for all 1,452 application users, controlled account activation,
   administrator non-activation, exclusion of refresh sessions, and the
   `email_auth_tokens` rollback decision.
7. **BLOCKED — cutover gate:** establish a write freeze, revalidate backup
   freshness/checksums, approve the production migration and application
   cutover, and name the rollback operator. The read-only conflict scan found
   zero primary-key and unique-key overlaps, but it is not permission to write.

**Final decision: NO-GO.** The package is prepared and locally validated, but
no production schema, data, Auth, Storage, SMTP, or application configuration
has been changed.
