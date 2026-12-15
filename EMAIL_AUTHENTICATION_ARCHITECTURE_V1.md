# Email Authentication Architecture V1

## Scope

Phase 16C-1 and the safe local portion of 16C-2 add an opt-in email-authentication layer while preserving local authentication as the default. No hosted Supabase Auth setting, SMTP provider, real account, or production cutover was changed.

## Boundaries

- `EMAIL_AUTH_ENABLED=false` remains the default.
- Local registration can be switched to pending-email-confirmation mode only when explicitly enabled.
- Candidate and employer roles remain the only public registration roles; administrator accounts are provisioned separately.
- The backend owns identity, role, status, token hashing, expiry, throttling, and session revocation.
- Email delivery is behind a server-only adapter. `mock` is the safe local default; `smtp` is configuration-only and requires Phase 16C-3 approval.
- Supabase Auth remains provider-managed when `AUTH_PROVIDER_MODE=supabase`; this phase does not create automatic identity links or change cloud Auth configuration.

## Token flow

1. Registration creates a `pending_verification` application user and a candidate/employer profile.
2. A random token is sent through the delivery adapter; only its SHA-256 hash is persisted.
3. Confirmation consumes the token once, checks expiry and activates the account.
4. Login remains unavailable while the account is pending or disabled.
5. Recovery requests have the same response for known and unknown addresses.
6. A recovery token is single-use and expiring; successful reset revokes all stored refresh sessions.

## Security decisions

Redirects are fixed to the configured application origin and the BFF uses existing HttpOnly cookies, CSRF tokens, and Origin validation. Tokens are never logged, returned in API responses, or written to reports. Recovery and resend requests are throttled per hashed address. Raw SMTP credentials remain server-only.

## External provider status

Hosted email delivery and branded Supabase templates are deferred to Phase 16C-3. The exact redirect allowlist, sender domain, SMTP credentials, and approved test mailbox must be reviewed before enabling them.

