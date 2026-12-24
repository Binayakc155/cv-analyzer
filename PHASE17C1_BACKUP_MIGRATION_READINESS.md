# Phase 17C-1 - Production Backup and Migration Readiness

Date: 2026-12-17  
Status: **HOST EXECUTION REPORTED COMPLETE - ACL-PROTECTED EVIDENCE REVIEW PENDING**  
Decision: **NO-GO for production mutation**

## Authorized read-only reconciliation completed

The original project was rechecked without mutation:

- Project `cv-analyzer-ai`, ref `webmgxidfqqiviconzhg`
- `ACTIVE_HEALTHY`, PostgreSQL `17.12.0.002`
- Migration history remains `20261211052050`, `20261211085224`, `20261211094208`
- Public Alembic revision remains `20261211_10`
- 13 Auth users; all 13 are confirmed; 0 currently banned; 0 deleted
- 5 application users: 4 active and 1 disabled
- 5 identity links, all `supabase` provider links; 0 Google links
- 0 identity links without an application user
- 0 application users without an identity link
- 9 Auth identities without a `supabase_identity_links` row; these are preserved as existing Auth identities and must not be auto-linked by email
- 0 duplicate application-email groups and 0 duplicate provider-subject groups

No email addresses, Auth subjects, tokens, passwords, or raw records were written to reports.

## Backup work and host evidence

The repository contains the reviewed host runner:

- `scripts/phase17c1_backup_and_reconcile.ps1`

It is designed to read protected environment files without printing values, require production project/TLS checks, create protected public-schema custom and schema-only backups, restore only into a generated PostgreSQL 17 loopback database, verify sanitized catalog counts and hashes, and remove the disposable restore database.

The authorized host later reported successful completion for:

- Fresh production backup
- Fresh local backup
- Isolated PostgreSQL 17 restore verification
- Disposable PostgreSQL 17 synthetic backup/restore rehearsal

The evidence files are ACL-protected from the managed agent. This agent therefore cannot independently verify the reported hashes, sizes, restore inventories, cleanup flags, or compatibility fields. The evidence paths supplied by the host are:

- `.tmp/phase17c1-backup/20261217044854/host_evidence_v1.json`
- `.tmp/phase17c1-e2e/20261217044805/rehearsal_evidence_v1.json`

The managed agent has not claimed those fields as verified. Production mutation remains prohibited.

## Required host-side evidence review

Run this from an authorized Windows PowerShell terminal in the repository root. It prints only statuses, counts, archive sizes, SHA-256 values, compatibility fields, and cleanup booleans:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\phase17c1_extract_sanitized_evidence.ps1
```

Do not paste environment-file contents, connection strings, passwords, Auth records, raw rows, or native PostgreSQL output into chat.

The summary must confirm:

1. Production custom and schema-only dumps are non-empty and readable by `pg_restore --list`.
2. The isolated restore is PostgreSQL 17 on `127.0.0.1:5433`, has the expected sanitized inventory, and is removed.
3. The synthetic rehearsal archive restores successfully, its checksum is unchanged, and both generated databases are removed.
4. PostgreSQL 19-to-17 compatibility has an explicit disposable-source result. A PostgreSQL 17-only source rehearsal does not satisfy this item.

## Email-token migration decision

Source inspection found `email_auth_tokens` referenced by `app/services/email_auth.py` and local email-auth tests. The active Supabase Auth path uses Supabase Auth endpoints and `supabase_identity_links` instead. The table is therefore a rollback-compatibility object, not an automatic production requirement.

The additive SQL remains prepared but unapplied:

- `evaluation/cloud_migration/phase17b0_email_auth_tokens_reconciliation.sql`
- SHA-256: `AC8649EE67CADA47F5AE47A6F8CA518191A89F4A809186FE9A471794B515B9D5`

No production schema decision will be made until the owner confirms whether local email authentication must remain a supported rollback mode after cutover.

## Storage and Auth configuration

- Production Supabase Storage remains empty: 0 buckets and 0 objects.
- Resume/report files remain on the local filesystem; no storage migration was attempted.
- Hosted Auth provider, SMTP, redirect, template, and organization-recipient settings are not exposed through the connected read-only tools. A private Dashboard snapshot is still required.
- The leaked-password-protection advisor warning remains unresolved and unchanged.

## Decision and next gate

**NO-GO.** Host execution is reported complete, but the managed agent cannot read the ACL-protected evidence. Production schema/Auth/data/Storage/configuration mutation remains unauthorized until the sanitized host summary confirms backup integrity, restore readability, cleanup, and the separate PostgreSQL 19-to-17 compatibility result.

The Phase 17C-2 plan is recorded in `PHASE17C2_PRODUCTION_MIGRATION_PLAN.md` and `reports/phase17c2_production_migration_plan_v1.json`. It includes the incremental `20261211_10` -> `20261211_11` operation, the identity-count reconciliation gate, the storage boundary, and one production approval checkpoint.
