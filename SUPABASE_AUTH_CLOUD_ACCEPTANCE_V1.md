# Supabase Auth Cloud Acceptance V1

## Current decision

Status: **implemented_not_accepted**.

Phase 16B-2 is not accepted for authentication integration because the
additive identity-mapping migration is applied and verified, but no live Auth
fixtures were created. The connected Supabase tools do not provide Auth Admin
user creation/deletion, and no server-side Auth Admin credential is available
in the ignored local environment. No real account or personal data was changed.

## Read-only cloud evidence

- Project `webmgxidfqqiviconzhg` is `ACTIVE_HEALTHY`, region `ap-northeast-1`, PostgreSQL `17.12`.
- Cloud Alembic baseline is `20261211_10` after the approved migration.
- `supabase_identity_links` is present with its PK, user FK, two uniqueness
  constraints and application-user index.
- All 22 existing public application tables have RLS enabled.
- The new identity table has RLS enabled with a backend-only policy for
  `cv_analyzer_app`; public, `anon` and `authenticated` table grants are zero.
- The runtime role `cv_analyzer_app` is login-capable but is not superuser, does not bypass RLS, and cannot create roles, databases or schemas.
- No `anon`, `authenticated` or `public` table grants were found.
- Security advisors returned no lints. Existing performance notices are informational and unrelated to this additive auth table.

## Migration result

`evaluation/cloud_migration/phase16b_identity_links_preview.sql` contains the
reviewed additive table, UUID foreign key, provider-subject/application-user
uniqueness, RLS, deny-by-default Data API grants, restricted backend policy,
Alembic baseline update and rollback preview. It was applied as Supabase
migration `20261211094208` and verified with read-only catalog queries. The
rollback remains reviewed but was not executed because no test rows exist.

## Remaining acceptance gate

The database migration gate is complete. The remaining non-production Auth
operation requires:

1. Provide a server-side Supabase Auth Admin credential through an ignored
   local environment file, or make an equivalent official Auth Admin connector
   available. It must not be sent through chat or committed.
2. Create five fictional, isolated Auth fixtures (candidate, employer,
   administrator, disabled application user and unmapped identity) using
   non-real addresses and generated passwords.
3. Explicitly map only the three active role fixtures by provider subject to
   pre-created fictional application UUIDs.
4. Run live sign-in, refresh rotation, logout, disabled/unmapped rejection,
   cross-role authorization and cleanup verification.
5. Revoke sessions and delete only those test fixtures and mapping/application
   rows after verification.

The actual `cv_analyzer_app` rollback-only CRUD check also requires a real
runtime-role connection; the connected cloud integration cannot impersonate
that role, so no privilege bypass was attempted. No production cutover or
real-account migration is included.
