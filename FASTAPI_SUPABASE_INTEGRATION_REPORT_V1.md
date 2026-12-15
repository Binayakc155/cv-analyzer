# FastAPI Supabase Integration Report V1

## Phase 16A-3 acceptance

Status: **PASS — local integration acceptance completed on 2026-12-11**.

The FastAPI runtime connected to the named Supabase project through the IPv4
shared session pooler on port 5432 using `cv_analyzer_app` and TLS
`verify-full` with the validated `prod-ca-2021.crt` certificate. The direct
IPv6 endpoint was not used.

## Evidence

- Administrator authentication: passed; the ignored administrator URI was
  removed after runtime provisioning and was not persisted in reports.
- Runtime role: `cv_analyzer_app`, login enabled, superuser disabled, RLS
  bypass disabled, role/database creation disabled, schema `CREATE` disabled.
- Schema: 21 application tables plus `alembic_version`, 35 foreign keys, 81
  indexes, 22 RLS-enabled tables, 22 RLS policies, zero unauthorized Data API
  grants, Alembic `20261208_09`.
- Database smoke test: fictional insert/update/select/delete completed in one
  transaction and rolled back; no fictional record persisted.
- FastAPI startup: `/health` and `/health/database` checks passed with status
  200.
- Local regression: full pytest suite passed (59 tests); six pre-existing scikit-learn
  serialization-version warnings were emitted.

## Security notes

The runtime password is stored only in the ignored `.env.cloud.runtime` file,
with local file permissions restricted by the setup workflow. The administrator
password was not written to runtime configuration. No service key, account,
resume, model artifact or personal record was migrated. RLS remains enabled;
the only added policy is a runtime-only read policy for the non-sensitive
`alembic_version` metadata table.

## Limitations and next gate

This is local integration evidence, not production-readiness, load,
penetration, backup-restore, or cross-region evidence. The known clean-database
Alembic duplicate-column history issue remains unresolved, and no Alembic
migration was run against Supabase. Phase 16B must remain separate and is not
started by this report.

Evidence files: `reports/cloud_database_integration_v1.json`,
`reports/cloud_schema_equivalence_v1.json`,
`reports/cloud_database_smoke_test_v1.json`, and
`reports/cloud_fastapi_verification_v1.json`.
