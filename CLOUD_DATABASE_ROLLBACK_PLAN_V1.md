# Cloud Database Rollback Plan V1

This plan keeps the verified local application database as the rollback source.
No local database or Supabase project was modified in Phase 16A-1.

## Before cloud execution

- Preserve the ignored local complete dump and schema-only dump under
  `.tmp/phase16a1-backup/`.
- Verify SHA-256 values in `reports/local_database_backup_verification_v1.json`.
- Confirm `pg_restore --list` succeeds.
- Capture the approved target project state, role grants, schema inventory and
  Alembic revision without recording credentials.

## Failure classes and response

| Failure | Response |
|---|---|
| Schema or SQL incompatibility | Stop before data import; keep target isolated; repair the handoff or migration plan. |
| Permission or RLS failure | Revoke the runtime identity, do not add permissive policies, and correct role/policy design in a disposable target. |
| TLS or connection failure | Keep `DATABASE_TARGET=local`; fix CA/network/pool settings without changing application authorization. |
| Application startup failure | Revert only ignored deployment configuration to local; do not edit models or local database data. |
| Data integrity failure | Stop cutover, quarantine the target, compare row-independent schema and fictional test records, and restore the isolated target if approved. |
| Authentication incompatibility | Do not migrate accounts or password hashes; defer to Phase 16B and keep local authentication active. |

## Restore procedure for an isolated database

1. Provision a disposable local PostgreSQL database with a scoped restore role.
2. Restore the custom-format archive with `pg_restore --no-owner
   --no-privileges --dbname=<isolated-db> cv_analyzer_complete_v1.dump`.
3. Verify table, index, foreign-key, constraint and Alembic inventories.
4. Run the local test suite against that isolated database.
5. Never use `--clean`, `DROP DATABASE`, or restore commands against the local
   application database.

The complete archive is not copied to tracked files or external services. It may
contain local development records, so access must remain restricted to the local
machine and the ignored backup directory.

## Cutover reversal

The application should switch only through an explicit deployment environment
change. If a cloud validation run is rejected, restore the last known local
configuration, restart the backend, verify `/health` and `/health/database`, and
run the local regression checks. Do not delete the cloud project or local data as
part of an emergency response.

## Phase boundary

This is a procedure, not an authorization to perform a cloud restore, migration,
role mutation or cutover. Those actions belong to a later approved phase.

