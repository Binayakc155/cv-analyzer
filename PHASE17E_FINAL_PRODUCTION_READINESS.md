# Phase 17E — Final Production Migration Readiness

Generated 2026-12-17. No production database, Auth identity, Storage object, or application cutover mutation was performed.

## Decision

**NO-GO pending host-side production verification and final execution approval.**

The migration package is executable and guarded, but production execution remains approval-gated.

## Current evidence

- Local source inventory: 1,468 users; 710 candidate profiles; 542 employer profiles; 216 administrators, all currently active in the local source.
- Local Supabase identity links: 2, including the repaired candidate mapping.
- Repaired mapping: existing application UUID and candidate data preserved; new subject mapped once; old subject unmapped; audit event recorded; local refresh sessions revoked.
- Full-dataset rehearsal: passed for 1,468 users, UUID preservation, foreign keys, idempotency, administrator activation restriction, and 253 unavailable resume exclusions.
- PostgreSQL 19→17 restore and backup verification: previously accepted.
- Security rehearsal: 24 RLS-enabled tables, 23 policies, 92 runtime grants, no runtime schema creation, and no anon/authenticated table grants.
- Production Storage buckets `resumes` and `reports`: private, no custom policies, no production objects uploaded by the runner.
- Phase 17D package validation: passed.
- Plan-only production executor validation: passed without mutation.
- `start_hybrid_production.ps1` is implemented; it validates cloud runtime configuration and starts FastAPI/Next.js only with `-Start`.
- Production wrapper now resolves the root `.env`, preserves non-empty duplicate variables, normalizes `SUPABASE_ADMIN_DATABASE_URI` in memory, and invokes the executor as a Python module.
- Browser authentication: operator reports all five requested tests passed.
- Password recovery: **DEFERRED / NOT TESTED** because the UI does not currently expose Forgot Password; no implementation was added.

## Host-side refresh still required

The agent sandbox could not complete live production TCP checks. The corrected read-only migration preflight reached the Supabase host and failed with Windows network permission `10013`; no writes occurred. Run from the authorized Windows host:

```powershell
& .\.venv\Scripts\python.exe -m scripts.phase17d_production_conflict_scan
& .\.venv\Scripts\python.exe -m scripts.phase17d_key_rotation_preflight --operator-confirmed-revocation
```

The key probe independently verifies only the replacement key. Revocation of the old key remains operator-confirmed unless dashboard audit evidence is supplied.

## Final execution sequence (approval required)

1. Create/verify a fresh protected backup and checksum from the authorized host using the existing Phase 17C backup runner.
2. Freeze writes and record the freeze timestamp.
3. Apply the reviewed `20261211_10 → 20261211_11` reconciliation SQL with the scoped migration identity.
4. Run the guarded data executor with the production target confirmations and optional Storage transfer.
5. Verify row counts, UUIDs, foreign keys, RLS, runtime grants, administrator disabled state, private Storage checksums, and application health.
6. Cut over the local FastAPI configuration to the production Supabase database/Storage environment, then restart the backend and frontend.

Production executor command, to be run only after final approval:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\phase17d_execute_production.ps1 `
  -ApproveProductionExecution `
  -ConfirmProductionTarget `
  -ConfirmDatabaseTarget `
  -ConfirmNoAuthMutations `
  -IncludeStorage `
  -ProjectRef webmgxidfqqiviconzhg
```

The executor preserves existing rows, excludes `refresh_sessions`, `email_auth_tokens`, and Alembic metadata, disables imported administrators, and never creates or changes Supabase Auth users.

## Cutover and rollback

Cutover uses `start_hybrid_production.ps1 -Start` after the reviewed production environment files are loaded. Do not place server keys in frontend environment files. The sandbox could not read the protected runtime file, so host-side launcher validation remains required.

Rollback requires stopping writes, restoring the last verified database backup into the approved recovery target, restoring Storage objects from the transfer manifest, and reverting backend environment selection. Auth identities and sessions are not rolled back by the data executor; obsolete sessions must remain excluded and users use normal Auth recovery. The existing rollback script intentionally stops for operator review rather than issuing a destructive restore automatically.

## Remaining migration-critical blockers

1. Host-side refresh of production conflict inventory and replacement-key probe.
2. Read-only migration preflight using the corrected wrapper.
3. Final independent evidence or operator audit evidence for old-key revocation.
4. Fresh backup/checksum verification immediately before the change window.
5. Final hosted Auth/SMTP redirect verification is reported complete by the operator; password recovery remains deferred.
6. Explicit production data-transfer authorization and write-freeze approval.
7. 253 missing resume binaries remain excluded; their rows and analyses are preserved and owner-only replacement remains required.
