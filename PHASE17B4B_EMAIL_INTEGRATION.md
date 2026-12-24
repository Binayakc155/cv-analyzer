# Phase 17B-4B — Rehearsal Email Integration

## Result

**BLOCKED / NO-GO for email acceptance.** No confirmation or recovery email was sent, so there is no claim of live delivery, token expiry, token reuse rejection, or mailbox-based session behavior.

## Read-only evidence

- Rehearsal project: `cv-analyzer-ai-rehearsal` / `klwxduuedqjeuiilorgm`.
- Project status: `ACTIVE_HEALTHY`; PostgreSQL `17.12.0.009`.
- Rehearsal migration history: `20261211_10` baseline followed by `20261211_11` incremental migration.
- Local rehearsal environment targets `https://klwxduuedqjeuiilorgm.supabase.co`, uses Supabase Auth mode, keeps Google OAuth disabled, and sets the local site URL to `http://127.0.0.1:13004`.
- The ignored temporary Auth Admin file is absent after the previous non-email run. No privileged credential was printed or recreated.
- The hosted Auth configuration, organization membership, SMTP mode, deployed templates, and redirect allowlist could not be read through the available database/project tools. The local template files are not proof that hosted templates were applied.

## Template and redirect review

The prepared templates use `{{ .TokenHash }}` and server-side `/auth/confirm` processing. The confirmation template uses `{{ .RedirectTo }}`; recovery uses the configured site URL and carries `{{ .RedirectTo }}` as the validated `next` destination. The application allowlists only `/verify-email`, `/reset-password`, and `/login` on the configured site origin.

Current Supabase documentation states that hosted built-in SMTP sends only to organization team addresses, currently permits two Auth emails per hour per project, and has no delivery SLA. It also states that free projects created after June 3, 2026 cannot customize hosted email templates while using the built-in sender without a custom email sender, Send Email hook, or paid plan. The rehearsal project was created in December 2026; therefore custom template deployment on default SMTP must be confirmed manually and may be entitlement-blocked.

Sources: [SMTP restrictions](https://supabase.com/docs/guides/auth/auth-smtp), [email templates](https://supabase.com/docs/guides/auth/auth-email-templates), [redirect URLs](https://supabase.com/docs/guides/auth/redirect-urls), and [Auth rate limits](https://supabase.com/docs/guides/auth/rate-limits).

## Required manual gate

1. In the rehearsal Dashboard, verify the approved test mailbox is an organization/team member; do not invite or bypass recipient restrictions.
2. Verify Email provider and Confirm email are enabled, default SMTP is selected, and the exact site/redirect URLs are saved for port `13004`.
3. If the Dashboard reports `entitlement_required` for custom templates, do not change plan or SMTP for this phase; record the default-template limitation.
4. Recreate the ignored `.env.cloud.rehearsal.auth-admin.local` from its example and paste a rehearsal-only server key locally. Never paste it into chat.
5. Only after those checks, run exactly one confirmation and one recovery test with the approved mailbox, opening each email manually once. Do not resend while the two-email hourly limit applies.

