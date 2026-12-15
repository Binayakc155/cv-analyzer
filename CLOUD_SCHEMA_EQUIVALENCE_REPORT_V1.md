# Cloud Schema Equivalence Report V1

## Result

Cloud schema equivalence **passed in Phase 16A-3** using the scoped
`cv_analyzer_app` runtime role over the IPv4 shared session pooler with
`sslmode=verify-full` and the validated Supabase CA certificate.

Observed evidence: 21 application tables plus `alembic_version`, 35 foreign
keys, 81 indexes, 22 RLS-enabled tables, 22 RLS policies, zero unauthorized
Data API grants, and Alembic revision `20261208_09`. No Alembic command was run
against Supabase.

## Expected baseline

- 21 application tables plus `alembic_version`.
- 35 foreign keys.
- 81 indexes as reported in the supplied Phase 16A-3 brief.
- Alembic marker `20261208_09`.
- No migrated accounts, password hashes, resumes, report binaries, or model
  artifacts.

The local verified schema snapshot remains the reference handoff. The known
fresh-database Alembic duplication issue remains unresolved; the snapshot
baseline must remain authoritative until a separately approved migration-history
repair is completed.

The verification script remains read-only. Investigate any future discrepancy
before changing the cloud schema.
