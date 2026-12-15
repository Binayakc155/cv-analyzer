# Supabase Auth Architecture V1

```text
Supabase Auth access token
          |
          v
FastAPI SupabaseTokenVerifier
  - signature / JWKS or Auth-server validation
  - issuer, audience, expiry, role=authenticated
  - anonymous and unsupported token rejection
          |
          v
supabase_identity_links(provider, provider_subject)
          |
          v
application users.id -> candidate/employer profiles and existing relationships
          |
          v
trusted database role/status authorization
```

The Supabase `role`, `user_metadata` and email claims are not application role
inputs. `user_metadata` is user-editable and is never used for authorization.
Application roles are read from the protected `users` record. An identity link
is created only by an explicit, approved process using the existing application
UUID and a verified ownership result; matching email strings alone cannot create
a link.

The additive migration `20261211_10` creates the mapping table with unique
provider-subject and application-user constraints and a foreign key to
`users.id`. It is reversible and has been tested on the isolated local test
database. It has not been applied to the Supabase cloud target, so cloud schema
equivalence is intentionally not claimed for the Phase 16B migration.

Supabase's current guidance exposes a project JWKS endpoint for asymmetric
signing keys and recommends Auth-server validation for legacy shared-secret
tokens. See:

- https://supabase.com/docs/guides/auth/jwts
- https://supabase.com/docs/guides/auth/jwt-fields
- https://supabase.com/docs/guides/auth/sessions

## Phase 16B-2 BFF boundary

The browser continues to call same-origin `/api/auth/*` and `/api/backend/*`
routes. Server routes select either the local FastAPI token flow or the
Supabase Auth REST flow from `AUTH_PROVIDER_MODE`; they never mix providers.
Supabase access and refresh tokens are stored only in the existing HttpOnly
cookies, and FastAPI remains the authority for application role, account
status and resource authorization. Middleware refreshes Supabase sessions
server-side and preserves the existing CSRF protection for browser mutations.
