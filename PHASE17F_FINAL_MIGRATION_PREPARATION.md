# Phase 17F — Final Production Migration Preparation

No production migration, Storage upload, Auth mutation, or hybrid service start was performed.

## Host-side preflight evidence

Operator-confirmed host execution passed:

- Production source identity: validated.
- Production target identity: validated.
- TLS and credentials: validated.
- Runtime target: `cloud`.
- Auth provider: Supabase.
- Storage backend: Supabase.
- Google OAuth: disabled.

## Required database-password rotation

The exposed `cv_analyzer_app` password must be replaced before cutover. Do not place it in chat or commit it.

1. From the authorized host, prepare a protected ignored admin environment containing only the existing administrator connection variables required by `scripts.provision_cloud_runtime`.
2. Run the existing approval-gated runtime-role provisioning command with `--execute`; it generates a new password locally, applies least-privilege role attributes, and writes the password only to the protected `.env.cloud.runtime` file.
3. Run the hybrid runtime preflight. It verifies the scoped role, TLS CA, project reference, Auth, and Storage configuration without printing credentials.
4. Remove any obsolete local password copy after verification, retaining only the protected runtime file required by the service.

Host-side commands:

```powershell
& .\.venv\Scripts\python.exe -m scripts.provision_cloud_runtime `
  --env-file .env.cloud.runtime.admin.local `
  --runtime-password-file .env.cloud.runtime `
  --execute

powershell -NoProfile -ExecutionPolicy Bypass -File .\start_hybrid_production.ps1
```

If the administrator environment is not already prepared, stop and configure it locally; do not substitute `.env.cloud.admin` as an application runtime file.

## Fresh backup and rollback preparation

Run immediately before the approved change window:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\phase17c1_backup_and_reconcile.ps1
```

Verify the generated evidence reports both archive checksums, readable TOCs, source counts, and isolated restore success. Do not delete the prior verified backup until the new evidence is accepted.

## Write-freeze procedure

1. Announce the maintenance window and stop application writes.
2. Stop background extraction, report-generation, upload, and application-submission workers.
3. Confirm no write-capable application process remains.
4. Create the fresh backup above.
5. Record the freeze timestamp and proceed only if backup and preflight checks pass.
6. Keep the local PostgreSQL source untouched until post-cutover acceptance.

## Production execution command

After the fresh backup, password rotation, write freeze, and explicit final approval:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\phase17d_execute_production.ps1 `
  -ApproveProductionExecution `
  -ConfirmProductionTarget `
  -ConfirmDatabaseTarget `
  -ConfirmNoAuthMutations `
  -IncludeStorage `
  -ProjectRef webmgxidfqqiviconzhg
```

The executor preserves existing rows and UUIDs, excludes obsolete refresh sessions, disables imported administrators, never creates Auth users, and verifies Storage checksums before recording uploads.

## Hybrid cutover

Validate without starting:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\start_hybrid_production.ps1
```

Start only after migration acceptance:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\start_hybrid_production.ps1 -Start
```

## Rollback

Stop writes and services, restore the newest accepted database backup into the approved recovery target, restore only Storage objects recorded as successfully transferred, revert to the local runtime environment, and restart the local stack. Do not automatically alter Supabase Auth identities or reuse obsolete refresh sessions. The guarded rollback command remains:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\phase17d_rollback_production.ps1 `
  -PlanOnly `
  -ProjectRef webmgxidfqqiviconzhg
```

## Decision

**NO-GO pending password rotation verification, fresh backup acceptance, write-freeze confirmation, and explicit production execution approval.**

