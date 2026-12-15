# Supabase default SMTP acceptance plan — Phase 16C-3

Status: approved configuration recorded; automated cloud execution is blocked by missing hosted Auth-management capability. Cloud settings have not been changed.

## Scope and qualification

This plan is for a restricted academic demonstration using Supabase's built-in Auth SMTP service. It does not establish production email deliverability, uptime, sender reputation, domain authentication, volume capacity or an SLA. Supabase documents the built-in service as best-effort, restricted to addresses authorized as project-team members, and currently limited to two Auth emails per hour.

No Gmail account, Google verification, App Password, custom SMTP credential or domain purchase is required for this plan. Optional custom SMTP remains supported for a future separately approved deployment and is documented only in `.env.supabase.smtp.example`.

## Current cloud baseline

The current Auth configuration was not readable from this local process: no publishable/anon project key is configured for a sanitized settings request, and the unauthenticated Auth settings request did not return a verifiable response. Therefore the following are pending cloud-side confirmation and are not claimed as current facts:

- Whether email provider is enabled.
- Whether email confirmations are enabled.
- The current Site URL and redirect allowlist.
- The organization/team recipients authorized for built-in SMTP.
- Current Auth email rate-limit counters.

The existing cloud identity mapping, RLS, CSRF, TokenHash exchange, role mapping and protected-route boundaries remain unchanged.

## Proposed exact settings

Apply only after explicit approval:

```text
Email provider: enabled
Confirm email: enabled (mailer_autoconfirm=false)
SMTP mode: Supabase built-in default; do not configure smtp_host, smtp_port, smtp_user or smtp_pass
Site URL: http://127.0.0.1:13000
Redirect URL: http://127.0.0.1:13000/auth/confirm
Redirect URL: http://127.0.0.1:13000/verify-email
Redirect URL: http://127.0.0.1:13000/reset-password
```

The Playwright harness uses isolated ports for regression tests; those temporary ports are not added to the hosted Auth allowlist. Actual email-link verification uses the stable `13000` origin.

Use the prepared templates:

- `evaluation/phase16c/email_templates/confirmation.html`
- `evaluation/phase16c/email_templates/recovery.html`

Both preserve the server-side TokenHash exchange through `/auth/confirm`, and the callback validates origin and destination path before setting HttpOnly cookies.

## Authorized recipients and test procedure

The built-in SMTP service must be tested only with an address explicitly authorized as a member of the Supabase project's organization/team. The recipient must be supplied and approved by the project owner; this workflow does not add team members, bypass recipient restrictions or send to arbitrary addresses.

After the owner approves the settings and confirms one authorized test mailbox, the acceptance runner should use at most one confirmation and one recovery request within the documented provider window, with no retry loop:

1. Create one fictional candidate Auth account using the approved mailbox only.
2. Confirm the registration email arrives; open the link once and verify the account becomes usable.
3. Confirm an unverified account cannot pass the application identity-mapping/protected-route checks.
4. Request one password recovery email; open it once and set a new password.
5. Verify the new password, refresh rotation, protected route access and logout/session revocation.
6. Revoke sessions and delete only the fictional fixture and mapping.

If delivery is delayed or the rate limit is reached, stop and report the provider result; do not resend repeatedly.

## Execution preflight — 2026-12-11

The authorized Supabase connection confirmed project `webmgxidfqqiviconzhg` is `ACTIVE_HEALTHY` on the free tier. Read-only SQL found zero matching records for `binaya32bit22@kcc.edu.np` in `public.users` and `public.supabase_identity_links`. The connected organization is named `binaya32bit22@kcc.edu.np`, but the available organization tool does not enumerate members; this is not treated as a definitive team-membership proof.

The connected Supabase tools do not expose hosted Auth configuration, organization-member enumeration, or Auth Admin account operations. Consequently no Auth setting, template, redirect, test identity, session, or email was changed. The exact Dashboard handoff is in `SUPABASE_DEFAULT_SMTP_DASHBOARD_HANDOFF_V1.md`, and the non-secret baseline is in `reports/phase16c3_auth_config_snapshot_v1.json`.

## Approval gate

No cloud Auth setting, email template or recipient/team membership is modified by this phase until the project owner approves the exact settings above and identifies the authorized fictional test mailbox. Live acceptance cannot be claimed without that manual mailbox inspection.

## Sources

- Supabase built-in/custom SMTP: https://supabase.com/docs/guides/auth/auth-smtp
- Supabase email templates and TokenHash exchange: https://supabase.com/docs/guides/auth/auth-email-templates
- Supabase redirect URLs: https://supabase.com/docs/guides/auth/redirect-urls
- Supabase Auth rate limits: https://supabase.com/docs/guides/auth/rate-limits
