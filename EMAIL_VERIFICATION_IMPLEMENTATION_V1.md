# Email Verification Implementation V1

## Implemented locally

- `email_auth_tokens` stores purpose, token hash, hashed address key, expiry, use time, and owner UUID.
- Registration is opt-in through `EMAIL_AUTH_ENABLED` and returns a generic confirmation-required response.
- Confirmation, resend, and invalid/expired/reused-link handling are implemented in FastAPI.
- Login rejects pending accounts through the existing generic credential failure path.
- Resend responses do not reveal whether an address exists and are throttled.
- The Next.js BFF adds CSRF-protected routes and pages for confirmation and resend.
- Mock delivery is used for tests; no email was sent to a real mailbox.

## Deliberately deferred

- Supabase hosted email settings, custom SMTP, sender-domain verification, templates in the dashboard, and live mailbox acceptance.
- Automatic Supabase identity linking. Existing explicit subject-based linking remains unchanged.
- Production activation and authentication cutover.

## Failure handling

Delivery failures roll back the pending transaction before the request completes. A later retry creates a fresh token; prior active tokens are invalidated when a new token is issued. Database changes are local-only in this phase.

