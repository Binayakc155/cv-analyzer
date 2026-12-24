# Phase 17A — Supabase Migration and Database Reconciliation Audit

Date: 2026-12-15  
Scope: read-only inspection; no schema, data, Auth, storage, or connection-target changes were performed.

## Decision

**NO-GO for Phase 17B execution.** The project is reachable and structurally close, but the migration history and target schemas are not yet reconciled. A reviewed baseline/snapshot strategy is required before any cloud application cutover.

## Current architecture

- Supabase Auth is the selected cloud identity provider, with immutable provider-subject mappings in `public.supabase_identity_links`.
- Application data currently uses local PostgreSQL through the scoped `cv_analyzer_app` role.
- The default application target remains local; no cloud database URL was activated.
- FastAPI remains responsible for authorization and role checks. Frontend authentication uses the same-origin BFF and server-managed cookies.
- Resume binaries and generated reports use local filesystem roots (`.data/resumes` and `.data/reports`); they are not currently Supabase Storage objects.
- Model artifacts remain local under `models/`; the registry records 71 verified files and about 2.81 GB. No model transfer was attempted.

## Live database comparison

| Measure | Local | Supabase | Finding |
|---|---:|---:|---|
| Engine | PostgreSQL 19.0 | PostgreSQL 17.12 | Test SQL/features on PostgreSQL 17 before cutover |
| Database/role observed | `cv_analyzer` / `cv_analyzer_app` | `postgres` / management connection | Runtime role and grants still need target-side cutover verification |
| Public tables | 24 | 23 | Local has `email_auth_tokens`; cloud does not |
| Public columns | 230 | 222 | Drift requires full column-level diff before migration |
| Foreign keys | 37 | 36 | Drift requires constraint reconciliation |
| Information-schema constraints | 245 | 235 | Includes PK/unique/check/FK differences |
| Indexes (`pg_indexes`) | 92 | 85 | Cloud has a duplicate-index advisor warning; do not delete during this audit |
| User triggers | 0 | 0 | No trigger drift observed by this count |
| RLS-enabled public tables | 2 | 23 | Local is not a security-equivalent target; cloud RLS must be preserved and tested |
| Alembic revision | `20261211_11` | `20261211_10` | Cloud is one application migration behind |
| Identity mappings | not counted in local catalog summary | 5 | Cloud records exist; preserve and reconcile explicitly |
| Application users | local database | 5 | Counts must be reconciled by approved data policy, not blind copy |
| Candidate profiles | local database | 3 | Same caution as above |
| Employer profiles | local database | 1 | Same caution as above |

Cloud table inventory contains the 23-table baseline and is missing only the local `email_auth_tokens` table. The cloud `learning_roadmaps` table is present. The local catalog also contains the newer migration-created email token table.

## Cloud project and extensions

The existing project `webmgxidfqqiviconzhg` is `ACTIVE_HEALTHY`, region `ap-northeast-1`, PostgreSQL `17.12.0.002`. Cloud-installed extensions observed include `pgcrypto`, `uuid-ossp`, `pg_stat_statements`, `supabase_vault`, and `plpgsql`. Local has only `plpgsql`. The application currently uses ordinary UUID/JSONB/timestamp/FK/index features, but extension-dependent defaults and functions must be checked in the final generated schema.

## Alembic reconciliation

The repository chain is:

`20261208_01` → `20261208_02` → `20261208_03` → `20261208_04` → `20261208_05` → `20261208_06` → `20261208_07` → `20261208_08` → `20261208_09` → `20261211_10` → `20261211_11`.

The known historical issue remains: the initial revision reflects current ORM metadata and later revisions add columns already present on a clean database. Therefore a clean `alembic upgrade head` is not safe without a repaired history or an approved snapshot baseline. The cloud is intentionally at `20261211_10`, while local is at `20261211_11`.

Recommended repair: create a reviewed, immutable cloud-equivalent baseline for a fresh PostgreSQL 17 database; preserve existing revision history; add a forward migration for `email_auth_tokens` only after its schema and RLS/grants are reviewed. Do not edit old applied revisions in place.

## Identity provisioning strategy

Retain `supabase_identity_links`. It binds the Supabase provider subject to an existing application UUID and records the email only as an audit snapshot. Provisioning should be an idempotent server-side workflow:

1. Verify the Supabase identity and email-confirmed state.
2. Look up the provider subject, never email alone.
3. If absent, create a normal application user with the default candidate role only.
4. Create the candidate profile in the same transaction.
5. Insert one explicit identity mapping with uniqueness enforcement.
6. Require a separate controlled workflow for employer/admin roles; public registration must never assign them.

Existing UUIDs and foreign keys must be preserved. Existing cloud Auth identities must not be overwritten.

## Security, privacy, and storage findings

- Cloud RLS is enabled on 23/23 public tables; this is a positive baseline and must remain enabled.
- Supabase security advisor currently reports one warning: leaked-password protection is disabled. This is a hosted Auth setting requiring separate approval; it was not changed.
- Performance advisor reports two unindexed foreign keys and one duplicate index, plus unused-index informational findings. These are follow-up items, not migration permission.
- No health advisor findings were returned.
- Local `.env.cloud.runtime` was present but could not be read by the audit process because of a Windows file-permission/ACL failure. It was not loosened or rewritten. Resolve access through the file owner/ACL process before relying on that runtime file.
- Credential files and Auth keys were not printed or copied into this report. The previously exposed key must remain revoked and must not be reused.
- Raw resumes, personal records, password material, Auth tokens, and model artifacts are excluded from the initial migration scope. Resume/report storage requires a separate encrypted-storage and authorization design before moving objects to Supabase Storage.

## AI/ML dependencies

The model registry reports 13/13 offline CPU runtime examples passed and 71/71 local artifact integrity checks passed. Selected model candidates include parsing/NER, taxonomy normalization, BERT/SBERT matching, ranking, inconsistency review, recommendations, skill-gap and roadmap components. They currently depend on local model paths and local filesystem/runtime resources. Database migration must not imply model deployment or model-quality claims.

## Safe migration plan

1. Freeze the current local database and take a new verified custom-format and schema-only backup.
2. Resolve the Alembic baseline issue in an isolated PostgreSQL 17 test database; prove upgrade, downgrade/re-upgrade where safe, and repeatability.
3. Produce a column/constraint/index/function/trigger/RLS/grant diff with an explicit allowlist for every difference.
4. Decide whether `email_auth_tokens` is in scope; if yes, add it through a new reviewed forward migration and cloud security review.
5. Provision separate migration and runtime identities; never use the admin connection in FastAPI.
6. Apply schema only to a non-production Supabase target or approved isolated resettable target, with TLS verification and `ALLOW_CLOUD_MIGRATIONS`.
7. Validate row counts, UUID/FK integrity, RLS, grants, identity mappings, Auth-to-local authorization, and application health.
8. Perform a small fictional/reference-data rehearsal. Do not copy real resumes or personal data until acceptance.
9. Use a staged read-only/canary cutover, then keep local PostgreSQL as rollback source until a defined observation window passes.

## Acceptance criteria for Phase 17B

- Fresh PostgreSQL 17 upgrade is repeatable from the approved baseline.
- Local/cloud schema diff is zero or every difference is approved and documented.
- Runtime role uses TLS, bounded pooling, least privilege, and cannot migrate or bypass RLS.
- All 23 current cloud RLS policies remain enabled and tested with candidate/employer/admin identities.
- Existing UUIDs, identity mappings, FK relationships, and approved row counts match.
- No secret appears in tracked files, reports, command arguments, or logs.
- Backend, frontend, auth, database, browser, model-runtime, and storage regression suites pass against the staged target.
- Rollback restores the local source without destructive overwrite.

## Required manual approvals/actions

- Approve the Alembic baseline/snapshot repair strategy.
- Approve whether `email_auth_tokens` belongs in the cloud schema.
- Resolve read access to `.env.cloud.runtime` without weakening repository or system security.
- Approve any hosted Auth security-setting change, including leaked-password protection.
- Approve the later non-production cloud rehearsal and explicit `ALLOW_CLOUD_MIGRATIONS` gate.

No Phase 17B operation was performed. This audit is complete and awaits approval.
