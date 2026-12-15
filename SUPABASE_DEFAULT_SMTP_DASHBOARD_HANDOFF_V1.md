# Phase 16C-3 — restricted default SMTP Dashboard handoff

The local preflight completed without cloud mutation. The authorized Supabase connection confirmed the project is active on the free tier, and read-only SQL found zero application users and zero identity links for `binaya32bit22@kcc.edu.np`.

The connected tools do not provide hosted Auth configuration, organization-member enumeration, or Auth Admin account operations. Therefore the remaining cloud steps must be performed in the Supabase Dashboard. Do not paste any secret key into chat or into the repository.

## 1. Confirm the recipient before sending mail

Open the project `cv-analyzer-ai` in the Supabase Dashboard and verify that `binaya32bit22@kcc.edu.np` is a current member of the project organization/team. The built-in SMTP service sends only to authorized team addresses. If the address is not shown as an authorized member, stop; do not invite or bypass the restriction for this test.

The local/cloud application-data preflight found:

- matching `public.users` accounts: `0`
- matching `public.supabase_identity_links` records: `0`

These checks do not inspect `auth.users` and do not authorize mail delivery by themselves.

## 2. Capture rollback values

Before saving anything, record the existing values in a private local note (not Git):

- Authentication → URL Configuration: Site URL and Redirect URLs.
- Authentication → Sign In / Providers → Email: enabled state, Confirm email state, and any custom SMTP toggle/fields.
- Authentication → Email Templates: Confirmation and Recovery templates.

The non-secret machine-readable baseline is [phase16c3_auth_config_snapshot_v1.json](reports/phase16c3_auth_config_snapshot_v1.json). It deliberately marks the hosted Auth values as unreadable rather than guessing them.

## 3. Apply only the approved configuration

In Authentication → URL Configuration, set:

```text
Site URL: http://127.0.0.1:13000
Redirect URLs:
  http://127.0.0.1:13000/auth/confirm
  http://127.0.0.1:13000/verify-email
  http://127.0.0.1:13000/reset-password
```

In Authentication → Sign In / Providers → Email:

- Keep Email provider enabled.
- Keep Confirm email enabled.
- Leave custom SMTP disabled/unconfigured so the built-in Supabase default SMTP remains selected.

In Authentication → Email Templates, paste the prepared files:

- Confirmation: `evaluation/phase16c/email_templates/confirmation.html`
- Recovery: `evaluation/phase16c/email_templates/recovery.html`

The templates use the server-side TokenHash callback at `/auth/confirm`; do not replace those links with a client-side bearer-token flow.

## 4. Run the restricted test

Only after the recipient is shown as authorized and the settings are saved:

1. Start the local app on port `13000`.
2. Create one fictional candidate account using only `binaya32bit22@kcc.edu.np`.
3. Request one confirmation email. Do not retry if delivery is delayed.
4. When the email is visible in the mailbox, open it and click the confirmation link once.
5. Verify confirmation, protected-route access, logout and session revocation.
6. Request one recovery email, click the recovery link once, set a test password, and verify the new session.
7. Revoke sessions and remove only the fictional application/Auth fixtures.

The hosted default service is best-effort and rate-limited. Supabase documentation currently describes a two-Auth-emails-per-hour project limit for the built-in service. Do not bypass recipient restrictions or resend repeatedly.

## Current acceptance state

Phase 16C-3 is **not accepted yet**. The Dashboard configuration was reported complete, and the runtime rollback-only verification passed. However, no Auth test user or email was created because the available tools cannot guarantee official Auth-user cleanup: the ignored `.env.cloud.auth-admin` file is absent and the connected tools expose no Auth Admin create/delete operation. Acceptance requires restoring that cleanup authority before the one-confirmation/one-recovery test begins.

The latest execution evidence is `reports/email_authentication_verification_v5.json`. No email was sent, so there is no inbox action yet.

Sources: [Supabase SMTP](https://supabase.com/docs/guides/auth/auth-smtp), [email templates](https://supabase.com/docs/guides/auth/auth-email-templates), [redirect URLs](https://supabase.com/docs/guides/auth/redirect-urls), and [Auth rate limits](https://supabase.com/docs/guides/auth/rate-limits).
