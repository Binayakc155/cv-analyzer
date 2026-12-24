# Phase 17B-2B — Final Local Remediation

Date: 2026-12-16

## Decision

**NO-GO for production migration. GO for the approved snapshot-baseline rehearsal path.**

No PostgreSQL 19 database, active application connection, Supabase production database, or real user data was modified.

## Historical migration compatibility

The `20261208_02` change is intentionally narrow: it validates an existing complete `refresh_sessions` object and fails on an incomplete or incompatible object; it creates the table when absent. Previously upgraded databases remain compatible because a complete table satisfies the validation and the revision remains applied.

Disposable PostgreSQL 17.12 verification:

- Snapshot baseline at `20261208_09` plus incremental `20261211_10` and `20261211_11`: passed in the prior rehearsal.
- Direct fresh `alembic upgrade head`: still fails, now at the next historical duplicate operation, `resumes.file_size_bytes` in `20261208_03`.
- Therefore the supported clean-install procedure is the reviewed schema snapshot baseline followed by incremental migrations. This is deterministic and does not silently skip objects.

## Retained evidence

The reviewed artifacts remain versioned locally with SHA-256 evidence:

- `evaluation/cloud_migration/schema_v1.sql`: `642EC7B247C92E9D562F221E5BF7187DD1CA4B5281D99A14A67678EBC16D21D4`
- `evaluation/cloud_migration/phase17b0_email_auth_tokens_reconciliation.sql`: `AC8649EE67CADA47F5AE47A6F8CA518191A89F4A809186FE9A471794B515B9D5`
- modified `20261208_02_auth_sessions.py`: `B9CA85344CE2052D4D7B5DBF0ED0BCC2CD78F9CBB47C9657D638C47F443AD9B0`

Full clean-vs-incremental normalized object manifests were not retained by the earlier disposable run; this remains a blocker for full hash parity acceptance.

## Credential ACL remediation

Both files remain ignored and untracked. `.env.rehearsal.local` has inherited modify access for `CodexSandboxUsers`; `.env.cloud.runtime` ACL inspection returns access denied. No ACL changes were made.

After explicit approval, run elevated PowerShell with these exact commands:

```powershell
$files = @('.env.rehearsal.local', '.env.cloud.runtime')
foreach ($file in $files) {
  $resolved = (Resolve-Path -LiteralPath $file).Path
  icacls $resolved /inheritance:r
  icacls $resolved /grant:r "${env:USERNAME}:(R)" 'SYSTEM:(F)' 'BUILTIN\Administrators:(F)'
  icacls $resolved /remove:g 'CodexSandboxUsers'
  icacls $resolved
}
```

Retain only the owning user read permission, SYSTEM full control and Administrators full control. Do not place passwords on the command line.

## Isolated Supabase rehearsal requirements

No cloud project was created. Before approval, prepare a separate non-production Supabase target with:

- project URL, publishable key, issuer and JWKS URL;
- separate migration identity and least-privilege runtime role;
- TLS verification and bounded session pooling;
- `DATABASE_TARGET=cloud-rehearsal` and explicit migration approval gate;
- synthetic candidate, employer and administrator identities only;
- tests for registration, confirmation, JWT validation, identity provisioning, duplicate subjects, roles, cross-user isolation, recovery, runtime grants, UUID-preserving transfer, backup and rollback.

The existing production project must not be used as a rehearsal target without explicit approval.

## Regression

The focused authentication suite previously passed 10 tests. `git diff --check` passes. No cloud or active local database writes occurred in this phase.

Remaining blockers are full retained schema manifests, direct historical-chain reconciliation beyond `20261208_02`, ACL approval/remediation, and an isolated Supabase rehearsal target.
