# Email Authentication Test Report V1

## Local result

The mocked-delivery acceptance test passed after applying local Alembic revisions `20261211_10` and `20261211_11`. It verified:

- pending registration and pre-confirmation login rejection;
- successful confirmation;
- reused confirmation rejection;
- duplicate/unknown recovery response equivalence;
- successful password reset;
- reused recovery rejection;
- refresh-session revocation after reset;
- old-password rejection and new-password acceptance;
- cleanup of the fictional fixture.

Frontend TypeScript typecheck and ESLint also passed.

## Not claimed

No real email was delivered, no mailbox was inspected, no SMTP provider was configured, and no live Supabase email setting was changed. The result is local implementation evidence only, not live email deliverability or production readiness.

