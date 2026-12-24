# Phase 17C-1 — Complete Backup Script Repair

Status: **HOST EXECUTION REPORTED COMPLETE - ACL-PROTECTED EVIDENCE REVIEW PENDING**

## Implemented repair

`scripts/phase17c1_backup_and_reconcile.ps1` now uses utility-specific PostgreSQL argument construction:

- `pg_dump`, `pg_restore`, and `psql` receive `--dbname=...`.
- `createdb` receives the destination database as a positional argument.
- `dropdb` receives `--if-exists` followed by the database name positionally.
- `PGPASSWORD`, `PGSSLMODE`, and `PGSSLROOTCERT` are scoped to each operation and restored in `finally` blocks.
- TLS options are not passed as unsupported PostgreSQL utility switches.
- Native stdout and stderr are captured separately; Windows PowerShell 5.1 stderr records cannot terminate the runner before `LASTEXITCODE` is read.
- Sanitized native stderr, actual exit code, and redacted argument lists are retained in rehearsal evidence.
- A disposable `-RehearsalEndToEnd` mode uses the same native execution functions for real PostgreSQL 17 `createdb`, `psql`, `pg_dump`, `pg_restore`, checksum verification, and cleanup.

## Latest failure diagnosis

The prior host run stopped at `pg_restore` with `RemoteException`. Because the old implementation merged native stderr into PowerShell's error stream while `$ErrorActionPreference` was `Stop`, it did not capture the PostgreSQL exit code or the actual stderr text. That exception alone is not evidence that PostgreSQL rejected the archive. The repaired runner now records both values safely.

The subsequent host evidence identified the PostgreSQL error: `ERROR: schema "public" already exists`, with `pg_restore` exit code `1`. The archive contains a `CREATE SCHEMA public` TOC entry, while a newly created database already has an empty `public` schema.

The restore path now performs a narrowly scoped preparation step before `pg_restore`:

1. Require host `127.0.0.1`, port `5433`, and a generated disposable database name.
2. Verify database ownership/connectivity and zero non-system relations/schemas.
3. Inspect the archive TOC for the `public` schema entry.
4. Run `DROP SCHEMA public;` without `CASCADE`.
5. Verify the schema is absent, then run `pg_restore --exit-on-error`.
6. Verify restored rows, table definition, constraints, checksum and cleanup.

This preparation is also applied to the isolated production-backup restore target. It cannot target production, the existing local database, or a cloud database because of the loopback/port/generated-name guards.

## Actual validation

- PowerShell parser: passed, exit code 0.
- Script self-test: passed, exit code 0.
- PostgreSQL 17 help: `pg_dump`, `pg_restore`, `psql`, `createdb`, and `dropdb` each returned exit code 0.
- PostgreSQL 19 help: `pg_dump` and `pg_restore` each returned exit code 0.
- Twenty previous failed run directories were inspected; zero backup files were present, so no valid backup was reused or overwritten.
- The restricted environment could not read the protected `.env.rehearsal.local` file, so the mandatory real database workflow was not claimed as passed.

## Host verification result

The authorized host reported the mandatory disposable PostgreSQL 17 backup/restore
run as successful. The evidence file is ACL-protected and cannot be read by the
managed agent, so this report does not independently claim the archive size,
checksum, restore inventory, or cleanup booleans. Run the sanitized extractor:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\phase17c1_extract_sanitized_evidence.ps1
```

The PostgreSQL 19-to-17 compatibility item remains **not executed** unless that
summary contains a separate disposable PostgreSQL 19 source result. The
production backup workflow remains NO-GO until the summary is reviewed.

## Required host verification

Run from the authorized Windows PowerShell account:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\phase17c1_backup_and_reconcile.ps1 -RehearsalEndToEnd
```

The mode creates two uniquely named synthetic PostgreSQL 17 databases, verifies rows and archive checksum, records native utility exit codes in `.tmp\phase17c1-e2e\<timestamp>\rehearsal_evidence_v1.json`, and removes both disposable databases. It does not read or modify production databases.

The production backup workflow remains approval-gated until the protected host
evidence has been reviewed and the separate PostgreSQL 19-to-17 result is
available.
