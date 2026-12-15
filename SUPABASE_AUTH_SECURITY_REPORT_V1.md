# Supabase Auth Security Report V1

## Passed locally

- Default authentication mode remains local; no silent fallback exists.
- Supabase mode validates HTTPS configuration, JWT signature, issuer, audience,
  expiry, subject and authenticated-user role.
- Anonymous tokens, unsupported algorithms, invalid signature/issuer/audience,
  expired tokens and missing mappings are rejected.
- Legacy HS256 does not accept a shared secret from application configuration;
  it requires the documented Supabase Auth-server verification path and a
  publishable key.
- Application roles come from the database user row, not user metadata or token
  role claims.
- Identity mapping requires explicit approval and verified ownership.
- No service-role key, administrator database credential, access token, refresh
  token or password was added to source, reports or frontend configuration.
- Existing RLS, Data API grants and Phase 16A-3 runtime role were not weakened.

## Not yet verified

- No approved isolated Supabase Auth test accounts were available for a live
  sign-in, refresh or sign-out verification.
- No cloud mapping migration was applied.
- The Next.js BFF now has an explicit provider-aware Supabase path for sign-in,
  session refresh, current-user resolution, protected-route refresh and
  current-session sign-out. Live provider behavior remains unverified until
  approved isolated Auth users are available.
- Email verification, reset email delivery, MFA and OAuth provider settings
  remain dashboard/configuration work and were not changed.
