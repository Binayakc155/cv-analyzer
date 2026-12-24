# Phase 17D — Final Production Migration Readiness

## Decision

**NO-GO for production migration and cutover.** No production mutation was performed.

The isolated Phase 17D Storage rehearsal is accepted for the tested scope based on the operator-provided result: synthetic upload, download/checksum verification, signed URL access, unauthenticated denial, deleted-object denial, and cleanup all passed in rehearsal project `klwxduuedqjeuiilorgm`.

## Accepted evidence reused

- PostgreSQL 19→17 restore and checksum verification passed.
- Production backup and isolated restore passed.
- Synthetic merge, JSONB adaptation, idempotency, rollback, foreign-key and refresh-session exclusion passed.
- Security replay passed: 24 RLS-enabled tables, 23 policies, 92 scoped runtime grants, and no unauthorized public API grants.
- Replacement Auth Admin key read-only probe returned HTTP 200; old-key deletion is operator-confirmed, not independently probed.
- Storage rehearsal passed in the isolated project; no production files were uploaded.

## Remaining blockers

1. **Hosted Auth, Brevo SMTP and redirects — BLOCKED.** Existing evidence explicitly records hosted provider settings, deployed templates, redirect allowlist, SMTP mode and recipient authorization as unverified. The database catalog cannot prove these Dashboard settings. Confirmation and recovery delivery, token reuse/expiry and post-reset session behavior therefore remain unaccepted.
2. **Production Storage authorization — BLOCKED.** Production `resumes` and `reports` are private, but no custom `storage.objects` policies were present in the read-only verification. Backend authorization code exists, but owner/application-sharing policies and the final policy review must be completed before uploads. The 253 unavailable resume binaries remain excluded while their records and analysis are preserved.
3. **Full-data executor — BLOCKED.** `scripts/phase17d_execute_production.ps1` validates the package and approval gates only. After target confirmation it deliberately throws `phase17d_execution_requires_separate_final_approval_and_operator_runbook`; it does not execute the 1,452-user/business-data merge or Storage transfer. No production execution command is therefore safe to provide yet.
4. **Orphan identity — BLOCKED.** The existing mapping and dependent data remain quarantined pending provider-subject ownership verification; no email-only linking or deletion is authorized.
5. **Key rotation — PARTIAL.** Replacement probe passed and the operator reported deletion of the exposed key. Independent revocation evidence is unavailable and must be retained from the Supabase dashboard/audit log.

## Authorization and signed URLs

The backend Storage path is server-mediated, keeps the server key out of browser code, checks candidate ownership or explicit active-application sharing, and uses short-lived signed URLs. The rehearsal verified signed URL issuance and access, but did not wait for expiration; post-expiry rejection remains a required live check. The production plan specifies a 300-second TTL and must enforce 60–900 seconds in configuration.

## Safe commands for review

Package-only validation (no production mutation):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\phase17d_execute_production.ps1 -PlanOnly -ProjectRef webmgxidfqqiviconzhg
```

Do not run an execution command yet. The current wrapper has no implemented full-data executor; production migration requires a separately reviewed executor, a final target confirmation, and an explicit approval after the blockers above are closed.

## Manual actions required

1. In the original project Dashboard, verify Auth email provider, Confirm email, site URL, redirect allowlist, confirmation/recovery templates, Brevo SMTP status and recipient/rate-limit settings; perform one controlled confirmation and recovery mailbox test.
2. Review and apply the narrowly scoped private Storage policies for owner access and active application-sharing access. Keep both buckets private and do not grant broad `authenticated` access.
3. Preserve dashboard/audit evidence for deletion of the compromised server key.
4. Record the orphan provider-subject ownership decision without matching by email alone.
5. Approve implementation/review of the actual full-data executor before any production mutation.
