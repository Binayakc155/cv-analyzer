# Cloud Database Security Verification V1

## Status

**Passed for Phase 16A-3 target-side verification.** The existing
`cv_analyzer_app` role was provisioned through the approved Supabase session
pooler using TLS certificate verification. The administrator URI was removed
after provisioning and was not written to reports or runtime configuration.

## Controls implemented locally

- Cloud mode requires explicit `DATABASE_TARGET=cloud`.
- Cloud mode rejects loopback URLs and requires `sslmode=verify-full`, a local
  CA certificate, and a scoped runtime password.
- Local/test targets are restricted to loopback hosts.
- Test configuration cannot target a remote/cloud database.
- Runtime engine construction strips URL passwords and passes the password only
  through driver connection arguments.
- Pooling is bounded and uses pre-ping, timeout, recycle, and safe rollback
  behavior.
- Provisioning is separate from runtime and requires an explicit `--execute`.
- No browser, frontend, service-role, or Supabase Data API credentials are used.

## Verified cloud controls

- Runtime login is enabled; superuser, `BYPASSRLS`, `CREATEDB`, `CREATEROLE`,
  and schema `CREATE` are disabled.
- Runtime DML is limited to the 21 application tables; no unauthorized Data API
  grants were observed.
- 22 public tables have RLS enabled. The only added policy is a runtime-only
  read policy for the non-sensitive `alembic_version` metadata table.
- TLS, schema equivalence, rollback-only CRUD, and FastAPI cloud startup passed.

No permissive browser policy, service key, administrator runtime credential,
account migration, or persistent smoke-test record was used.
