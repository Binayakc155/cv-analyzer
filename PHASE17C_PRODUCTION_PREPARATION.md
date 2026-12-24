# Phase 17C-0 — Production Supabase Readiness and Migration Checkpoint

Date: 2026-12-17  
Status: **READ-ONLY DISCOVERY COMPLETE — NO-GO FOR PRODUCTION MUTATION**

## Scope

This phase inspected the original Supabase project and the repository migration/authentication/storage implementation. No production schema, Auth user, data, Storage object, role, grant, RLS policy, SMTP setting, or application connection was changed.

Production target:

- Project: `cv-analyzer-ai`
- Project reference: `webmgxidfqqiviconzhg`
- Organization: `klrowonwaxffhzabfkop`
- Region: `ap-northeast-1`
- Status: `ACTIVE_HEALTHY`
- PostgreSQL: `17.12.0.002`
- Database host: `db.webmgxidfqqiviconzhg.supabase.co`
- Current public Alembic revision: `20261211_10`
- Cloud migration history: `20261211052050`, `20261211085224`, `20261211094208`

The rehearsal project was not mutated. Its previously accepted non-email evidence remains separate and is not treated as production evidence.

## Production inventory evidence

The following counts came from read-only Supabase project metadata/catalog queries. Values are aggregate counts only; no email addresses, tokens, passwords, JWTs, or row contents were recorded.

| Area | Observed production state | Interpretation |
|---|---:|---|
| Public application tables | 23 | Production is not an empty target |
| Public columns | 222 | Current `20261211_10` shape |
| `information_schema` constraints | 235 | Kept separate from `pg_constraint` count |
| PostgreSQL constraints (`pg_constraint`) | 69 | Catalog-level constraint count |
| Public indexes | 85 | Catalog-level public index count |
| Foreign keys | 36 | Catalog-level FK count |
| RLS tables / policies | 23 / 23 | Every public table has RLS enabled; one policy per table in the observed state |
| Application users | 5 | Existing application identities must be preserved |
| Candidate profiles | 3 | Existing candidate data exists |
| Employer profiles | 1 | Existing employer data exists |
| Supabase Auth users | 13 | Auth is non-empty; treat identities as protected existing users |
| Identity links | 5 | Existing explicit mappings must be preserved |
| Resumes/jobs/applications | 0 / 0 / 0 | No such production application records were observed |
| Storage buckets / objects | 0 / 0 | Current binaries are not in Supabase Storage |
| Public sequences/functions/triggers | 0 / 0 / 0 | No application-owned catalog objects observed in those categories |

Supabase query-log evidence for the last queried 24-hour window contained 71 pgbouncer events and 16 PostgreSQL events. This confirms recent database activity, but it is not a complete traffic or user-activity proof; production must be treated as active until the owner confirms otherwise.

## Security baseline

Read-only role and grant checks found:

- `cv_analyzer_app` can log in, but is not superuser, cannot create roles/databases, has no replication privilege, and does not bypass RLS.
- `anon`, `authenticated`, and public table grants were zero in the observed public-table grant check.
- Application tables use backend-only policies for `cv_analyzer_app`; the `alembic_version` read policy is also restricted to that role.
- Supabase security advisors reported one warning: Auth leaked-password protection is disabled. No setting was changed. Recommended remediation is the Dashboard Auth password-security setting after a separate approval.
- The runtime role is distinct from the database provisioning/admin identity. The `postgres` and service-role semantics were not used for application runtime.

The project has platform-managed PostgreSQL extensions. Relevant application compatibility is favorable for UUID, JSONB, timestamptz, ordinary keys, indexes, and foreign keys. PostgreSQL 17 is the production target; PostgreSQL 19 is retained only as the local rollback/source environment.

## Exact schema difference

The current production catalog matches the accepted `20261211_10` baseline. The validated `20261211_11` target adds one application-owned table and only its dependent objects:

| Object | Production | Validated target | Action status |
|---|---|---|---|
| `public.email_auth_tokens` | absent | present | Not applied |
| `email_auth_tokens.id` UUID PK | absent | present | Not applied |
| `email_auth_tokens.user_id` FK to `public.users(id)` with `ON DELETE CASCADE` | absent | present | Not applied |
| `purpose`, `token_hash`, `email_key_hash`, `expires_at`, `used_at`, `created_at` | absent | present | Not applied |
| `uq_email_auth_tokens_token_hash` | absent | present | Not applied |
| Five `ix_email_auth_tokens_*` indexes | absent | present | Not applied |
| RLS enabled / `cv_analyzer_app` backend-only policy | absent | present | Not applied |
| Public/anon/authenticated grants | none for absent table | revoked; runtime CRUD only | Not applied |

Evidence hashes:

- Baseline snapshot `evaluation/cloud_migration/schema_baseline_20261211_10.sql`: `3ECA1F26B95A6DD897E9FABB40B9E5BB6C02542E749B6C44E2F3449D1E822571`
- Final local target `evaluation/cloud_migration/schema_final_20261211_11.sql`: `5F074961A481B8DE1BF20ABE3185F764C042237E3604845C6F081D799EF9FDA6`
- Proposed reconciliation SQL `evaluation/cloud_migration/phase17b0_email_auth_tokens_reconciliation.sql`: `AC8649EE67CADA47F5AE47A6F8CA518191A89F4A809186FE9A471794B515B9D5`

`email_auth_tokens` is used by the legacy/local email-token implementation (`app/services/email_auth.py`). The active Supabase Auth BFF path uses Supabase Auth `/signup`, `/token`, `/verify`, `/recover`, `/user`, and `/logout` endpoints and explicit `supabase_identity_links`; it does not use this local token table. Therefore the table must be retained in the versioned target for the explicit local rollback path, but it should not be applied to production merely to make counts equal. If production continues with Supabase Auth only, the smallest production schema action may be **no action**. A final decision requires approval of the local-auth rollback policy and review of the proposed SQL.

## Authentication implementation review

The existing architecture can be preserved without a rewrite:

1. Next.js server routes call Supabase Auth with the publishable key on the server, never from browser code with a secret key.
2. Supabase access and refresh tokens are placed in HttpOnly cookies; a separate non-HttpOnly CSRF cookie is used for mutation protection.
3. The same-origin BFF has an explicit method/path allowlist and sanitizes model provenance metadata.
4. FastAPI verifies ES/RS/PS/EdDSA JWTs through the configured JWKS issuer/audience and rejects unsupported, expired, anonymous, or malformed tokens.
5. `supabase_identity_links` resolves the provider subject to a database-controlled application UUID. Missing mappings are rejected for normal resolution.
6. New verified email identities may create only candidate application accounts. Existing application accounts are not linked by email alone.
7. Roles are read from the application database, not from user metadata or client input. Employee/admin self-registration is not permitted.
8. Disabled application users are rejected, and role dependencies enforce candidate/employer/administrator boundaries.
9. Google routes remain configuration-gated and are not required for this migration.
10. Resume/report binaries remain local filesystem artifacts with ownership/path/checksum validation. They are not in production Supabase Storage.

The local email-token routes remain an explicit rollback implementation and must not silently become active when `AUTH_PROVIDER_MODE=supabase`.

## Local/source and rehearsal limitations

- The host showed PostgreSQL 17 on port 5433 and PostgreSQL 19 on port 5432, with both services running.
- The existing local backup is readable and its manifest was verified, but the current local catalog could not be re-queried in this agent run because the local password was not available to the process. The observed local `20261211_11` state is historical evidence, not a new claim of current live verification.
- Local private artifacts remain outside the migration scope: `.data/resumes` contains 76 files, `.data/reports` contains 511 files, and the model registry records 71 verified artifacts. No personal files, resumes, report binaries, or model artifacts were copied to production.
- The protected `.env.cloud.runtime` file could not be read by the agent. The user previously supplied host-side evidence that both runtime credential files were restricted to the authorized Windows user; current agent-side re-verification remains blocked by ACLs. No ACL was changed in this phase.
- The connected project tools do not expose the hosted Auth URL configuration, provider toggle, SMTP settings/templates, organization-recipient membership, or Auth-user email confirmation state. These must be captured from the Dashboard before email or production cutover acceptance.

## Backup and rollback plan — not executed

The following is the required pre-mutation sequence, not evidence of a completed production backup:

1. Freeze application writes and record the exact project reference, migration revision, role/grant/RLS state, Auth configuration, Storage inventory, and sanitized row counts.
2. Create and checksum a production schema/data backup using the authorized Supabase backup/`pg_dump` procedure. Store it outside Git with credentials excluded. Verify list/readability before mutation.
3. Export a catalog manifest and retain the exact proposed migration SQL hash.
4. Apply only the approved additive migration, if the rollback/local-auth decision requires `email_auth_tokens`; never apply the snapshot baseline to this existing project.
5. Re-query schema, constraints, indexes, RLS, grants, runtime connectivity, and application health.
6. Roll back by restoring the verified backup or by applying the reviewed down procedure only after confirming no dependent records exist. Do not delete existing Auth identities as a schema rollback.
7. Keep the prior runtime connection available until post-cutover acceptance passes.

The local verified backup evidence is not a substitute for a fresh production backup:

- `.tmp/phase16a1-backup/cv_analyzer_complete_v1.dump`: SHA-256 `48403283134E4056C75874CF275B75A104FAD796E0B01F0D9283721DB1C45096`
- `.tmp/phase16a1-backup/cv_analyzer_schema_v1.sql`: SHA-256 `92C852C7250F0AF69B5F845C5B9EE8DB1F01DAE2BF7C691A49F25628E7CCF178`
- `production_backup_status`: **not created in this read-only phase**

## Production migration plan after approval

### Phase 17C-1 — reconcile and rehearse

- Resolve the decision on `email_auth_tokens`.
- Compare the production catalog to the baseline using matching catalog metrics and normalized definitions.
- Produce the smallest additive migration only if approved.
- Rehearse that exact SQL against a disposable PostgreSQL 17 database and the isolated Supabase rehearsal project.

### Phase 17C-2 — backup and security gate

- Capture the fresh production backup and manifest.
- Confirm runtime role password/TLS/hostname through an ignored local file or host-side secure script.
- Resolve leaked-password protection in the Dashboard or explicitly record the accepted risk.
- Verify no public Data API grants, RLS coverage, role grants, Auth settings, and Storage state changed unexpectedly.

### Phase 17C-3 — controlled production schema change

- Apply only the reviewed additive migration through the supported migration mechanism, with `ALLOW_CLOUD_MIGRATIONS` explicitly enabled and the exact project reference checked.
- Never use `postgres` or an Auth secret key as application runtime credentials.
- Stop immediately on any unexpected object, row-count, lock, RLS, grant, or migration-history difference.

### Phase 17D — data, Auth identity, and Storage migration

- Migrate only explicitly approved synthetic/reference records first.
- Preserve application UUIDs and foreign keys; map existing Supabase Auth subjects explicitly to application UUIDs.
- Never create or overwrite `auth.users` through SQL or link accounts by email alone.
- Keep the current local resume/report artifacts out of production until a separate privacy, Storage bucket, object-key, signed-download, checksum, and rollback plan is approved.
- Revoke temporary sessions and remove only fixtures created by the rehearsal.

### Phase 17E — cutover and acceptance

- Switch only the isolated deployment environment first, run backend/frontend/RLS/authorization/AI workflow regression, and compare health/logs.
- Cut over only after explicit approval and a documented rollback window.

## Mandatory approval checkpoint

**Decision: NO-GO for production migration or any production mutation.**

The current project is active and non-empty, the production backup has not been created, hosted Auth/SMTP configuration is not machine-verified, local catalog re-verification is blocked by the protected local credential, and the `email_auth_tokens` requirement is a policy decision rather than a safe automatic schema action.

Before any production schema, Auth, data, Storage, role, grant, RLS, SMTP, or connection mutation, the owner must approve a checkpoint containing:

- the confirmed project reference and organization;
- the current non-empty inventory above and whether those identities/records are real or disposable;
- a fresh production backup with checksum/readability evidence;
- the exact normalized schema diff and reviewed migration SQL/hash;
- the identity-mapping and Storage migration scope;
- runtime-role/TLS/grant/RLS verification;
- downtime/write-freeze and rollback criteria;
- explicit approval to execute the named production migration.

Required manual preparation before that checkpoint: capture the hosted Auth/SMTP/redirect/template configuration in a private local note, provide authorized local database read access through the existing ignored credential file or host-side command (never chat), and decide whether the local email-token rollback path must remain deployable.

## Official documentation reviewed

- [Supabase Database Migrations](https://supabase.com/docs/guides/deployment/database-migrations) — remote changes should remain in migration history; direct remote edits create sync problems.
- [Supabase Storage Buckets](https://supabase.com/docs/guides/storage/buckets/fundamentals) — private buckets require RLS/signed access and are the appropriate model for sensitive resume files.
- [Supabase JWT Signing Keys](https://supabase.com/docs/guides/auth/signing-keys) — JWT signing and key rotation are separate from publishable/secret API keys.
- [Supabase API key migration](https://supabase.com/docs/guides/getting-started/migrating-to-new-api-keys) — publishable keys are client-side, secret keys are server-only and bypass RLS.
- [Supabase Changelog](https://supabase.com/changelog.md) — current CLI/API changes were checked before planning; no release was used as a reason to bypass the repository migration history.

## Phase 17C-1 continuation

The authorized read-only identity reconciliation was rerun. It found 13 confirmed Auth identities, 5 application users, 5 explicit Supabase identity links, 0 duplicate application-email groups, 0 duplicate identity groups, 0 broken application links, and 9 Auth identities without an application link. The nine unmapped identities are preserved as existing identities and are not eligible for email-only linking.

The backup and restore runner is [scripts/phase17c1_backup_and_reconcile.ps1](scripts/phase17c1_backup_and_reconcile.ps1). Its PowerShell syntax check passed. The managed environment rejected its host execution because creating protected local files containing production application data requires elevated host access. No backup or restore was falsely reported as complete. Full Phase 17C-1 details are in [PHASE17C1_BACKUP_MIGRATION_READINESS.md](PHASE17C1_BACKUP_MIGRATION_READINESS.md) and [reports/phase17c1_backup_migration_readiness_v1.json](reports/phase17c1_backup_migration_readiness_v1.json).
