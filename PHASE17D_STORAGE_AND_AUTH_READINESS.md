# Phase 17D — Storage and Hosted Auth Readiness

## Scope

Read-only verification of the operator-created production buckets in project `webmgxidfqqiviconzhg` (`webmgxidfqqiviconzhg`). No bucket, policy, object, database, Auth, or SMTP mutation was performed by the runner.

Bucket creation is recorded as operator-performed from the user-provided confirmation; it was not recreated or changed by this task.

## Actual Storage verification

- `resumes`: exists and `public=false`.
- `reports`: exists and `public=false`.
- `storage.objects` and `storage.buckets`: RLS enabled; FORCE RLS disabled.
- Custom policies on those tables: zero.
- Objects in either bucket: zero.
- The standard Supabase table grants were visible in the catalog. They do not by themselves make a private bucket public; effective file access still depends on RLS and the private-bucket access path.

The live catalog returned null for the bucket-level limit and MIME columns, which is consistent with the dashboard's default configuration reported by the operator. The stated 50 MB limit therefore remains an operator-confirmed dashboard setting, not an independently readable catalog value.

## File inventory compatibility

Existing evidence records 487/487 report references available and 72/325 resume references available. 253 resume binaries remain unavailable and must not be uploaded or silently replaced. The existing application accepts PDF, DOCX, and TXT resumes; reports are JSON, PDF, or CSV. The proposed reviewed MIME allowlists are recorded in `reports/phase17d_storage_bucket_verification_v1.json`, but were not applied.

No maximum-file-size comparison can be claimed for every migration object because the production buckets are empty and 253 resume source files are missing. Before upload, enforce the 50 MB per-object limit and reject any over-limit file before transfer.

## Backend-mediated access plan

The current FastAPI implementation remains filesystem-backed. A Supabase Storage cutover is therefore not silently enabled. The reviewed design is:

1. Keep both buckets private.
2. Browser code calls same-origin FastAPI endpoints only; it receives neither a service key nor a direct unrestricted Storage client.
3. FastAPI authenticates the HttpOnly-cookie session and resolves the explicit Supabase identity mapping.
4. Resume access requires candidate ownership, or an explicit active application-sharing relationship for the limited employer operation allowed by the application rules.
5. Report access rechecks object authorization on every read/download.
6. Storage policies must be reviewed from the existing ownership/sharing schema before execution; no generic `authenticated` allow policy is proposed or applied.
7. Use short-lived signed URLs only after authorization, with the existing 300-second review value; do not expose storage paths.
8. Keep source files until checksum, ownership, and download verification succeed. Missing resume records remain unavailable and support owner-only replacement.

## Hosted Auth and SMTP status

Hosted Auth provider, email-confirmation setting, SMTP provider/rate limits, templates, Site URL, and redirect allowlist were not exposed by the read-only database catalog. They remain unverified and are a blocker for final acceptance.

Manual read-only checks in the production dashboard:

1. Authentication → Sign In / Providers → Email: confirm enabled and email confirmation remains enabled.
2. Authentication → SMTP Settings: record provider, sender, rate-limit state, and any recipient restrictions; do not change settings.
3. Authentication → URL Configuration: verify the final frontend callback, confirmation, and recovery URLs exactly; remove obsolete localhost entries only after cutover approval.
4. Authentication → Email Templates: verify confirmation and recovery links preserve the supplied redirect/token parameters and do not point to an obsolete port.
5. Authentication → Password Security: record leaked-password protection availability; do not weaken password checks.

## Decision

`NO-GO` for production Storage/Auth cutover at this point. Storage bucket privacy is verified, but policy execution, object migration, the 253 missing resume files, hosted Auth/SMTP configuration, and final production migration approval remain outstanding.

Machine-readable evidence: `reports/phase17d_storage_bucket_verification_v1.json`.
