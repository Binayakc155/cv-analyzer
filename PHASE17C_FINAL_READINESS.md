# Phase 17C Final Production Migration Readiness

Generated: 2026-12-17  
Decision: **NO-GO for production mutation**

This report consolidates the authorized host evidence, the read-only local
catalog audit, and the remaining isolated compatibility gate. No production
schema, data, Auth, Storage, role, grant, RLS, SMTP, or application
configuration was modified.

## Evidence status

The authorized host summary reports:

- Production project `cv-analyzer-ai` / `webmgxidfqqiviconzhg`: PostgreSQL
  17.12, Alembic `20261211_10`, 23 public tables, 222 public columns, 5
  application users, and 5 identity links.
- Local `cv_analyzer`: PostgreSQL 19.0, Alembic `20261211_11`, 24 public
  tables, 230 public columns, 1,452 application users, and 2 identity links.
- Production archive size 83,882 bytes and local archive size 920,681 bytes;
  the supplied host summary says both TOC checks and the production isolated
  restore passed, with disposable cleanup complete.

The protected host evidence files remain unreadable from this agent context,
so those backup claims are recorded as **host-reported**, not independently
re-read here. The supplied sanitized summary did not include the production
archive SHA-256 value.

## Verified local PostgreSQL classification audit

`scripts/phase17c_final_readiness.py --local-only` completed a read-only query
against the actual local database. Its machine-readable output is
`reports/phase17c_final_readiness_v1.json`.

| Signal | Actual result |
|---|---:|
| PostgreSQL version | 19.0 |
| Alembic revision | `20261211_11` |
| Total application users | 1,452 |
| Candidate-role users | 698 |
| Employer-role users | 540 |
| Administrator-role users | 214 |
| Active users | 1,294 |
| Disabled users | 158 |
| Local password hashes present | 1,448 |
| Passwordless application users | 4 |
| Candidate profiles | 698 |
| Employer profiles | 540 |
| Users with resumes | 325 |
| Explicit identity-mapped users | 2 |

The application `users` schema has no source, import, or seed provenance
columns. Repository inspection found two exact fictional seed records in
`scripts/seed_database.py`; the database query confirmed two matching rows
using role/profile attributes as well as the known fictional fixture values.
Neither matched an identity mapping. Therefore:

- 4 users are classifiable from available non-email-only evidence (2 known
  repository seed records and 2 explicit identity-mapped users).
- 1,448 users remain **unclassified**, not automatically labeled as training,
  evaluation, imported, or real users.
- No training/evaluation users are identifiable from the application database
  metadata.
- No automatic creation of 1,452 Supabase Auth accounts is proposed.

The repository seed script hash used for provenance is recorded in the JSON
report; no user emails, UUIDs, passwords, or row contents were recorded.

## PostgreSQL 19-to-17 compatibility gate

Implemented mode:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\phase17c1_backup_and_reconcile.ps1 -Postgres19To17
```

The mode is restricted to a generated `cv17c1pg19dst_<12 hex>` database on
`127.0.0.1:5433`. It uses PostgreSQL 17 `pg_restore`, checks the archive TOC
with both PostgreSQL 17 and 19 utilities, removes only an empty disposable
`public` schema without `CASCADE`, restores with `--exit-on-error`, verifies
server version, all public table row counts, catalog counts, schema dump
hashes, archive checksum, and cleanup, and never touches PostgreSQL 19's
application database.

Validation status:

- PowerShell parser: passed.
- Utility-specific argument and TLS-environment self-test: passed.
- Real protected archive restore: **passed** on the authorized host. The
  supplied evidence reports restore exit code 0, PostgreSQL 17.12, 24 tables,
  230 columns, 37 foreign keys, 92 indexes, 1,452 users, 2 identity links,
  Alembic `20261211_11`, checksum re-verification, and disposable database
  cleanup.
- PostgreSQL 19-to-17 compatibility: **host-reported passed**. Evidence:
  `.tmp/phase17c1-pg19-to-pg17/20261217051808/postgres19_to17_evidence_v1.json`.
  The ACL-protected evidence file is not readable in this managed agent
  context, so this is host-evidence acceptance rather than an independent
  re-read. No existing database was modified.

The compatibility gate is complete within the authorized host-evidence scope;
do not repeat the restore unless the evidence is found to be stale or corrupt.

## Schema-definition reconciliation

The two schema-only files are ACL-protected from this managed agent. The
authorized host rerun after the parser correction passed with raw normalized
hash equality, semantic definition equality, and zero definition differences.
The earlier four differences were randomized PostgreSQL dump guard lines
(`\restrict`/`\unrestrict`) and one guard concatenated with `CREATE SCHEMA
public`; they were not schema-object differences. The comparator now removes
both guard forms before statement parsing while preserving `CREATE SCHEMA
public`.

The host result also explains the index count: 57 explicit `CREATE INDEX`
statements plus an estimated 35 constraint-backed indexes equals the catalog
total of 92. The dump comparator now records both categories explicitly.

`scripts/phase17c_schema_definition_compare.py` performs an object-level
comparison on the authorized host. It reports raw normalized hashes, object
categories, missing/extra objects, paired normalized definitions, and the
explicit-versus-constraint-backed index accounting; it does not connect to
PostgreSQL or read data rows. The parser fix is regression-tested, and the
host-passed result is recorded in
`reports/phase17c_schema_definition_comparison_v1.json`:

```powershell
& .\.venv\Scripts\python.exe .\scripts\phase17c_schema_definition_compare.py
```

The result is written to
`reports/phase17c_schema_definition_comparison_v1.json`. A raw hash mismatch
with `semantic_definition_match=true` is formatting/order-only; any listed
definition difference is a real parity blocker and must be reviewed.

## Auth identity reconciliation

The authorized host report confirms 13 confirmed Supabase Auth users, 5
application users, 5 identity links, 4 valid mapped Auth users, 9 unmapped Auth
users, 1 mapping without a current Auth user, and zero duplicate mapping
groups. The orphan aggregate audit found one active candidate application
account, one candidate-profile dependent row, and one identity-link dependent
row. No Auth or application record was modified.

The updated collector now diagnoses the orphan in aggregate only: provider,
application-role, account-status, and dependent-record counts are queried with
parameterized SQL and raw provider subjects/application UUIDs are never
written to the report. Cross-project ownership or whether the subject came
from a deleted Auth identity cannot be established from the current project
alone.

```powershell
& .\.venv\Scripts\python.exe .\scripts\phase17c_final_readiness.py --with-production
```

It compares actual Auth UUIDs with `provider_subject` values in the production
`supabase_identity_links` table and reports only aggregate counts. It does not
link by email, modify Auth, or write to PostgreSQL. Cross-project ownership or
whether the subject came from a deleted Auth identity cannot be established
from the current project alone and remains an explicit evidence gap.

Safe remediation policy for the orphan: leave the mapping and its related
application account unchanged, do not delete or recreate the Auth user, and
hold it out of any merge or cutover. Reconcile it only with an authorized
provider-subject export or historical project evidence; any later correction
must be an explicit subject-based operation, never an email-only link.

## Proposed production schema operation

The only known schema difference is the additive `email_auth_tokens` object
set required by the validated target revision `20261211_11`:

- `public.email_auth_tokens` with UUID primary key.
- `user_id` foreign key to `public.users(id)` with `ON DELETE CASCADE`.
- Unique `token_hash` constraint.
- Five reviewed indexes.
- RLS enabled.
- No `PUBLIC`, `anon`, or `authenticated` table privileges.
- `SELECT/INSERT/UPDATE/DELETE` only for `cv_analyzer_app`.
- `backend_only` policy with `USING` and `WITH CHECK` true for that runtime
  role.

The reviewed SQL is
`evaluation/cloud_migration/phase17b0_email_auth_tokens_reconciliation.sql`
with SHA-256
`AC8649EE67CADA47F5AE47A6F8CA518191A89F4A809186FE9A471794B515B9D5`.
It remains unapplied. The active Supabase BFF does not use this legacy local
email-token table, but the local rollback path does; production application
of this additive migration therefore remains approval-gated.

Proposed execution sequence after all gates pass:

1. Freeze application writes and record the exact production target, revision,
   backup checksum, Auth count, and Storage inventory.
2. Verify the production migration identity is distinct from
   `cv_analyzer_app`; do not run as the runtime role.
3. Apply the reviewed additive SQL transaction against the original project.
4. Record Alembic revision `20261211_11` only after object-level verification;
   never stamp a partial schema.
5. Verify the table, eight columns, foreign key, unique constraint, five
   indexes, RLS, policy, grants, and zero public-facing grants.
6. Recheck Auth identity mappings by provider subject and verify all existing
   production records remain present.
7. Run protected API, role, RLS, and regression checks.

No step above is authorized yet.

## Data and identity migration strategy

- Preserve the five existing production application UUIDs, profiles, identity
  links, and all foreign-key relationships.
- The approved Phase 17D scope includes all 1,452 application records, but the
  1,448 unclassified records require a protected merge manifest and explicit
  data-transfer authorization. They are not automatically Auth accounts.
- Preserve all 13 existing Auth users. Do not delete, merge, overwrite, or
  email-link them. An unmapped Auth identity requires an explicit subject-based
  provisioning/linking decision or remains unable to access application data.
- Supabase Auth password hashes are not copied through the application data
  migration. Existing Auth identities remain the password authority; any new
  application identity requires the approved registration/provisioning flow.
- Local resume/report files remain outside PostgreSQL. Production Storage is
  reported empty, while local inventory reports 76 resume files and 511 report
  files. Storage migration requires a separate privacy-scoped manifest,
  ownership mapping, checksum verification, and rollback plan; it is not part
  of this readiness gate.

## Remaining blockers and decision

1. The 1,448 unclassified local users require a provenance/ownership decision
   before any data merge.
2. Hosted Auth/SMTP/redirect settings and leaked-password protection require a
   current Dashboard/API snapshot before cutover.
3. Storage migration is blocked by 253 missing resume references and remains a
   separate privacy, ownership, capacity, and rollback task.
4. A privileged server-only key was previously visible in the working
   conversation context; it must be revoked/rotated before any production
   operation. The value is not recorded in this report.

The PostgreSQL 19-to-17 compatibility gate and corrected schema-definition
comparison are host-reported passed; the remaining blockers are provenance,
hosted configuration, storage remediation, and key rotation.

**Final decision: NO-GO for production migration.** The backups may be treated
as accepted within the authorized host evidence scope, but production schema or
data mutation must wait for the PG19→17 result, exact Auth reconciliation, and
an explicit consolidated execution approval.
