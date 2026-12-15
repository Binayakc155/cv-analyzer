# Supabase Gmail SMTP proposal — Phase 16C

Status: prepared locally; not applied to the Supabase project.

## Compatibility result

Supabase Auth accepts a custom SMTP host, port, username, password and sender address. Gmail documents `smtp.gmail.com` with authenticated STARTTLS on port `587`; a dedicated Gmail account and a Google App Password are therefore compatible with the Supabase SMTP fields. This is protocol compatibility, not a delivery or production-readiness guarantee.

| Setting | Proposed value |
| --- | --- |
| Auth email enabled | `true` |
| Confirm email | `true` (`mailer_autoconfirm=false`) |
| SMTP host | `smtp.gmail.com` |
| SMTP port | `587` |
| SMTP security | STARTTLS; do not use plaintext |
| SMTP user/admin/from | the same dedicated Gmail address |
| SMTP password | Google App Password, never the normal account password |
| Sender name | `CV Analyzer AI` |
| Site URL | `http://127.0.0.1:13000` |

The exact Management API payload is intentionally not executed:

```json
{
  "external_email_enabled": true,
  "mailer_autoconfirm": false,
  "smtp_admin_email": "<dedicated-gmail-address>",
  "smtp_host": "smtp.gmail.com",
  "smtp_port": "587",
  "smtp_user": "<dedicated-gmail-address>",
  "smtp_pass": "<google-app-password>",
  "smtp_sender_name": "CV Analyzer AI"
}
```

## Redirect allowlist

```text
http://127.0.0.1:13000/auth/confirm
http://127.0.0.1:13000/verify-email
http://127.0.0.1:13000/reset-password
```

The browser regression harness uses an isolated per-run port, so those test ports must not be added to the hosted Supabase allowlist.

## Templates and flow

Prepared templates are under `evaluation/phase16c/email_templates/`. They use Supabase's `TokenHash`, `SiteURL` and `RedirectTo` variables and send confirmation/recovery links through the server-side `/auth/confirm` endpoint. That endpoint validates the destination against the configured origin, exchanges the token, places the session in HttpOnly cookies, and rejects arbitrary external redirects.

Local authentication remains the default. Supabase mode supports the prepared confirmation, resend, recovery and password-update paths, but public registration remains fail-closed until a separately approved explicit identity-link registration flow is selected. No email address is used for automatic identity linking.

## Minimum manual setup

1. Create a dedicated Gmail account for this academic demonstration; do not use a personal or production mailbox.
2. Enable Google 2-Step Verification.
3. Create one Google App Password for this project. If App Passwords are unavailable because the account is managed, security-key-only, or enrolled in Advanced Protection, stop and use another approved SMTP provider.
4. Put the address and App Password only in the ignored root file `.env.supabase.smtp`. Never paste the key into chat, a tracked file, a command line, or a report.
5. Review this proposal and approve the exact hosted Auth settings before any Supabase dashboard or Management API change.
6. After approval only, apply the settings and test confirmation/recovery using the dedicated mailbox.

Revoke the App Password when the demonstration is finished.

## Sources

- Supabase custom SMTP: https://supabase.com/docs/guides/auth/auth-smtp
- Supabase email templates and server-side token exchange: https://supabase.com/docs/guides/auth/auth-email-templates
- Supabase redirect URLs: https://supabase.com/docs/guides/auth/redirect-urls
- Supabase password recovery: https://supabase.com/docs/guides/auth/passwords
- Google Gmail SMTP settings: https://support.google.com/mail/answer/7104828
- Google App Password requirements: https://support.google.com/accounts/answer/185833
