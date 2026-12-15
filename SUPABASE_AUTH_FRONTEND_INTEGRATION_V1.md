# Supabase Auth Frontend Integration V1

The Next.js BFF now supports explicit provider selection through the server
environment variable `AUTH_PROVIDER_MODE`.

In `supabase` mode:

- `/api/auth/login` calls Supabase Auth password sign-in server-side.
- `/api/auth/refresh` and protected-route refresh use Supabase refresh-token
  rotation server-side.
- `/api/auth/me` validates the access token through FastAPI's JWKS and explicit
  `supabase_identity_links` mapping.
- `/api/auth/logout` requests current-session sign-out and always clears local
  cookies. Provider revocation remains subject to the live provider result and
  token expiry behavior.
- Browser JavaScript receives neither the publishable key nor refresh tokens.
- CSRF and same-origin BFF protections remain in place for browser mutations.

Required server-only frontend settings in `frontend/.env.local`:

```text
AUTH_PROVIDER_MODE=supabase
SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_PUBLISHABLE_KEY=sb_publishable_...
```

Do not use a service-role or secret key here. Registration remains blocked in
Supabase mode until an approved account-provisioning and explicit mapping flow
exists. The default local mode is unchanged.

Local verification completed: TypeScript typecheck, ESLint with zero warnings
and diff whitespace validation. Live verification is pending the cloud gate in
`SUPABASE_AUTH_CLOUD_ACCEPTANCE_V1.md`.
