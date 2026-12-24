# Phase 17D — Blocker Resolution Update

Status: **NO-GO; production mutation remains disabled**

This update accepts the previously completed backup, PostgreSQL 19-to-17,
schema-comparison, and PlanOnly evidence. Those validations were not repeated.

## Completed local work

- Fixed the conflict scanner's local authentication defect. The scanner now
  uses the same `load_env`, `parse_pg_uri`, `connect_read_only`, and TLS target
  construction used by Phase 17C, including the `POSTGRES_APP_PASSWORD`
  fallback from the protected local environment.
- Added the project-target assertion for `webmgxidfqqiviconzhg` and enforced
  `verify-full` with the configured CA.
- Added three focused regression tests; all passed.
- Ran a read-only storage recovery inventory. The 253 missing resume references
  have zero content-hash-and-size recovery candidates in the approved local
  roots. No files were copied, deleted, or uploaded.
- Ran key-rotation preflight. The local server-only key file is ignored and
  untracked and contains a modern secret-key format. Revocation and replacement
  cannot be proven without a Dashboard action, so no key operation was run.
- Corrected the merge rehearsal JSONB insertion path. Python container values
  are now wrapped with Psycopg's `Jsonb` adapter through the shared
  `scripts/phase17d_migration_adapters.py` module; ordinary columns are not
  adapted. The production package validator and approval-gated wrapper point to
  the same adapter, avoiding a second JSONB conversion path.
- Added a catalog policy count and explicit RLS reconciliation. The reviewed
  SQL snapshot reports two RLS-enabled tables and two policies, while the
  read-only isolated Supabase catalog records 24 RLS-enabled tables and 23
  policies. This is a snapshot discrepancy, not permission to add generic
  policies.
- Added `evaluation/cloud_migration/security_manifest_20261211_11.json` as the
  version-controlled, sanitized security-manifest location. It distinguishes
  original production (`webmgxidfqqiviconzhg`) from the temporary rehearsal
  (`klwxduuedqjeuiilorgm`) and records the expected 24/24/23 security gate.
  The checked-in file now contains the exact production extraction already
  retained in the manifest and the rehearsal catalog obtained through the
  read-only Supabase MCP query. It includes the 23 policy definitions, role
  attributes, 92 runtime table grants, schema ACLs, and default privileges; it
  does not invent the missing 21 policy definitions.
- Added `scripts/phase17d_security_manifest.py`, a read-only host-side catalog
  extractor, and `scripts/phase17d_security_rehearsal.py`, which replays only
  that exact catalog on a disposable PostgreSQL 17 database. Unknown roles,
  missing policies, runtime schema creation, and unverified manifests fail
  closed. No Supabase role, policy, grant, or RLS setting is changed.
- The production package now declares the same security manifest alongside the
  shared JSONB adapter. The replay accepts the catalog-listed Supabase roles,
  including the default-privilege owner `supabase_admin` and built-in
  `pg_database_owner`, while still rejecting unknown roles and service-role
  table grants. The offline package validator and focused tests cover this
  boundary.

## Host-only boundary

The corrected conflict scanner reaches the host-network boundary in the
managed execution environment. The authorized host execution now reports
`read_only_verified`, with zero primary-key and unique-key overlaps and no
production mutation. Its command was:

```powershell
& .\.venv\Scripts\python.exe .\scripts\phase17d_production_conflict_scan.py
```

The scanner reported `phase17d_conflict_scan_status=read_only_verified`.
The functional isolated merge rehearsal has already completed on the authorized
host. Its synthetic merge, JSONB adaptation, idempotency, rollback, identity
mapping, foreign-key, refresh-session exclusion, and cleanup checks passed.
The old report's RLS blocker was caused by the two-policy SQL snapshot, not by
the merge operations. The exact 24-table/23-policy catalog is now recorded in
the versioned manifest, so the merge rehearsal does not need to be repeated.

```powershell
& .\.venv\Scripts\python.exe -m scripts.phase17d_security_rehearsal --manifest .\evaluation\cloud_migration\security_manifest_20261211_11.json
```

The security replay creates and removes only a generated `p17d_security_*`
database on `127.0.0.1:5433`; it never contacts Supabase production and never
migrates refresh sessions.

## Remaining manual actions

1. In the original Supabase project Dashboard, revoke the previously exposed
   server-only key and create a replacement secret key. Do not paste either
   value into chat or commit it.
2. Save the replacement only in the protected, ignored local credential file
   under the existing `SUPABASE_AUTH_ADMIN_KEY` name. Re-run the key preflight
   and verify that the file remains ignored, untracked, and ACL-restricted.
3. Resolve the 253 missing resume references from a protected source, or mark
   them explicitly excluded. Do not upload files until ownership, checksums,
   private bucket policies, capacity, and rollback are approved.
4. In the Dashboard, record the current Auth email provider, confirmation and
   recovery settings, redirect allowlist, SMTP mode/rate limits, and leaked
   password protection status. Supabase documents leaked-password protection
   as a Pro-and-above feature; do not purchase it for this project.
5. Record an owner-approved disposition for the one orphan provider subject;
   preserve it unchanged unless a separate explicit operation is approved.
6. From the authorized host, run the disposable security rehearsal against the
   completed manifest:

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File .\run_phase17d_security_reconciliation.ps1
   ```

   The wrapper replays the completed manifest and writes only a sanitized
   disposable local PostgreSQL 17 rehearsal report. Add `-RefreshCatalog` only
   when a new read-only catalog extraction is explicitly needed. It must report
   `security_rehearsal_verified` before the RLS blocker can be closed.

Evidence: `reports/phase17d_blocker_resolution_v1.json`,
`reports/phase17d_storage_recovery_v1.json`,
`reports/phase17d_key_rotation_preflight_v1.json`, and
`reports/phase17d_production_conflict_scan_v1.json`. The merge runner is
`scripts/phase17d_merge_rehearsal.py`; its host result is written to
`reports/phase17d_merge_rehearsal_v1.json`.

The security-catalog artifacts are `evaluation/cloud_migration/security_manifest_20261211_11.json`,
`scripts/phase17d_security_manifest.py`,
`scripts/phase17d_security_rehearsal.py`, and
`reports/phase17d_security_rehearsal_v1.json`.

No production schema, data, Auth, Storage, SMTP, role, grant, RLS, or
application configuration was changed.
