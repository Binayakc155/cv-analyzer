# SMTP Provider Comparison V1

Reviewed 2026-12-11 against provider pages and current Supabase documentation.

| Option | Free usage observed | Domain/recipient constraints | Fit for this academic project |
|---|---|---|---|
| Supabase default SMTP | 2 Auth emails/hour; best-effort and no SLA | Only project-team-authorized addresses; not production delivery | Good for local exploration only; not approved for unrestricted testing |
| Resend | 3,000 transactional emails/month and 100/day on the free plan | Sender domain setup and provider account controls still apply | Strong candidate if a verified sender domain and test mailbox are approved; no paid overage |
| MailerSend | 500/month and 100/day on the free plan | One sending domain; account approval and sender setup apply | Usable bounded test option, but lower quota and account setup overhead |
| Brevo | Free tier exists; exact allowance should be rechecked at setup time | Sender/domain verification and current account limits apply | Possible alternative; not selected without current SMTP credentials and policy review |
| SendGrid | Current public offer is a time-limited trial rather than a clearly permanent free tier | Account, sender verification, and trial terms apply | Not selected for a no-paid academic baseline |

## Recommendation

Keep the built-in Supabase service for constrained exploration only, and keep the application in mocked local delivery until a provider, sender domain, and explicitly approved test mailbox are available. Resend is the leading free-tier candidate, but it is not approved or configured by this phase. Do not enable pay-as-you-go or any paid plan.

## Sources

- Supabase SMTP: https://supabase.com/docs/guides/auth/auth-smtp
- Supabase limits: https://supabase.com/docs/guides/auth/rate-limits
- Resend pricing: https://resend.com/pricing
- MailerSend pricing: https://www.mailersend.com/pricing
- Brevo pricing help: https://help.brevo.com/hc/en-us/articles/208589409-About-Brevo-s-pricing-plans
- SendGrid trial notice: https://support.sendgrid.com/hc/en-us/articles/35270136965403-Overview-of-60-Day-Free-Trial-Plans-for-New-SendGrid-Accounts

