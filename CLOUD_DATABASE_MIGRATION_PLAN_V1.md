# Cloud Database Migration Plan V1

Phase 16A-1 is preparation only. No Supabase connection, schema mutation, role
creation, data upload, or paid operation was performed by Codex.

## Current evidence

- Local service: `postgresql-x64-19`, running on port `5432`.
- Local PostgreSQL: `19.0`; target supplied for Supabase: `17.12`.
- Local database: `cv_analyzer`, accessed as the scoped `cv_analyzer_app` role.
- Application tables: `21`; including `alembic_version`, the public table count is
  `22`.
- Current and only Alembic head: `20261208_09`.
- Live ORM metadata matches all 21 application tables and their columns.
- The local database contains existing development records. They were not copied
  into the tracked cloud handoff files.

Evidence: `reports/cloud_schema_inventory_v1.json`.

## Required migration gates

1. Review `evaluation/cloud_migration/schema_v1.sql` and verify it against the
   empty Supabase project.
2. Resolve the clean-database Alembic history issue described in
   `SUPABASE_SCHEMA_COMPATIBILITY_V1.md`. The current first revision creates the
   current ORM metadata, while later revisions add columns already present in
   that metadata. Offline generation found duplicate `ADD COLUMN` operations.
3. Approve the one-time empty-project snapshot strategy or a separately reviewed
   migration-history repair. Do not edit already-applied local revisions during
   this phase.
4. Provision separate cloud migration and runtime identities through a secure
   administrative channel. Passwords must not enter SQL files, Git, logs, or the
   frontend.
5. Obtain and pin the Supabase CA certificate. Prefer `sslmode=verify-full`.
6. Apply the security baseline only after the role/RLS transaction-context design
   is approved. `security_v1.sql` intentionally does not create permissive RLS
   policies or runtime grants.
7. Execute schema and security checks against a disposable cloud validation target
   before any application cutover.

## Migration order

### A. Local preservation

The complete custom-format dump and a schema-only dump are stored under ignored
`.tmp/phase16a1-backup/`. `pg_restore --list` verified that the complete archive is
readable. No restore was run because no disposable restore database was approved.

### B. Empty cloud schema

The handoff schema is a snapshot of the verified local PostgreSQL schema and
includes an Alembic marker for `20261208_09`. It has no application rows, user
passwords, password hashes, resume contents, model files, or credentials. Apply
it only to the empty approved project, then verify all objects before granting
runtime access.

Alembic remains authoritative for future revisions. The snapshot marker must not
be used to hide a mismatch between the applied schema and the migration history.

### C. Data migration

The first cloud dataset should be schema-only, followed only by approved fictional
demonstration or non-sensitive reference data. Do not migrate real resumes,
personal data, existing accounts, password hashes, report binaries, or model
artifacts. Authentication migration is deferred to Phase 16B.

### D. Application validation

Run migration-head checks, table/constraint/index inventory, connection/TLS
checks, API health, CRUD/rollback tests, role authorization tests, and report
privacy tests against a disposable target. Keep local development and the local
isolated test database unchanged during this work.

## Rollback summary

Keep the local database and local storage as the rollback source of truth. If
cloud validation fails, stop application cutover, revoke the cloud runtime
identity, preserve the failed-target evidence, and restore only an isolated
disposable database from the local dump for diagnosis. Never use `--clean` against
the local application database.

See `CLOUD_DATABASE_ROLLBACK_PLAN_V1.md` for the detailed procedure.

## Phase boundary

Phase 16A-1 is complete as a local preparation pass with blockers. Phase 16A-2
must not begin until the migration-history strategy, schema handoff, cloud role
architecture, TLS settings, and RLS policy approach are explicitly approved.

